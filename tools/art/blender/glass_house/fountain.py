"""喷泉：石头刻的几层百合花盘，一层比一层大，最底下是八瓣的水池；喷的不是水，是热蜡，火一灭就停在半路冻住了。
石头：水池每一瓣一面，瓣与瓣之间夹一根小烛柱；当中一根拧着的柱子顶着花盘，盘就是一朵开平的百合，瓣尖往外卷；顶上一只含苞的百合。
蜡：从苞口冒出来，漫满一层就从瓣尖上翻下去，挂到下一层。上头连成厚厚一片，底下分成长短不一的几股，够得着的就接住，够不着的停在半空坠着一滴。故意空出几片瓣没淌到，看得见里头的石头。
长度米，原点在喷泉正中的地上。角度从正前方（朝镜头）往右数，单位度。"""
import functools, math, numpy as np
import plan as p, kit as k, carve, wax
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, noise1, tube, lathe, flame
from garden import cord, pillow
from drape import Vol, curtain, fill, puddle, way
UP = A(0, 0, 1)

# ---------- 尺寸（最前头那一座，三米高） ----------
POOL = dict(n=8, d=.80, q=.40, h=.50, wall=.12, level=.468)      # 水池：几瓣、每瓣的圆心离正中多远、每瓣的半径、沿多高、壁多厚、蜡面多高
BOWLS = [dict(z=1.38, R=.88, H=.40, r=.105, n=12), dict(z=2.05, R=.58, H=.29, r=.078, n=9), dict(z=2.56, R=.345, H=.20, r=.055, n=6)]      # 花盘，从下往上：沿多高、多大、多深、柱颈多粗、几片瓣
TOP = 2.55                                                       # 花苞从哪里起
PIER = .046                                                      # 水池凹角里小墩子的半径
STUBS = {6: (3.3, .17, 1), 5: (3.0, .075, 0), 7: (2.9, .11, 0)}   # 哪几个墩子上站的是真蜡烛（第几个: 半径厘米、多高、点没点）；别的墩子上是一朵石头的焰


# ---------- 石头 ----------
def ring(r, z, t, turns, lobes=3, sides=9):
    """一圈绞绳。"""
    n = max(24, int(math.tau * r / (t * .55))); a = np.arange(n) * math.tau / n; return cord(np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z], np.full(n, t), lobes, turns, .20, sides, closed=True)


@functools.lru_cache(None)
def spread(nu=30):
    """花盘的剖面：贴着柱子起头，往外翻平，瓣尖再往下卷。返回 (往外, 往上)，都化成从 0 到 1，往上那一栏最高处是 1。"""
    u = np.linspace(0, 1, 400); b = np.radians(4 + 80 * ss(.02, .74, u) ** .85 + 88 * ss(.80, 1, u)); d = 1 / 399; x = np.r_[0, np.cumsum(np.sin((b[1:] + b[:-1]) / 2) * d)]; z = np.r_[0, np.cumsum(np.cos((b[1:] + b[:-1]) / 2) * d)]
    q = 1 - (1 - np.linspace(0, 1, nu)) ** 1.35; return np.interp(q, u, x / x.max()), np.interp(q, u, z / z.max()), q


def petal(R, H, r0, half, th, nu=34, nv=17, open_=.62, cup=.13, drop=0.0):
    """一片石头瓣，像把浅勺子：half 是这片占多宽（弧度的一半）。边上抬一点，当中一道筋、两边各一道浅沟；从 open_ 往外两边收成尖。有厚薄，边是圆的，不像纸。瓣朝 +x，原点在盘沿的高度。"""
    x, z, u = spread(nu); rho = r0 + (R - r0) * x; zz = (z - 1) * H - drop; w = half * np.where(u < open_, 1.0, np.clip(1 - np.clip((u - open_) / (1 - open_), 0, 1) ** 2.1, 0, 1) ** .58); v = np.sin(np.linspace(-1, 1, nv) * math.pi / 2); e = np.abs(v)
    dx, dz = np.gradient(rho), np.gradient(zz); l = np.hypot(dx, dz); N = np.c_[-dz / l, dx / l]                                # 朝上（朝里）的法线
    W = np.minimum(rho * w, .5 * R * half); fade = ss(0, .18, u) * np.clip(1.25 - u, 0, 1); off = cup * v[None] ** 2 * W[:, None] * (ss(.05, .5, u) * (1 - .75 * ss(.55, .88, u)))[:, None] - W[:, None] * fade[:, None] * (.10 * np.exp(-(v / .12) ** 2) - .060 * np.exp(-((e - .36) / .13) ** 2) + .035 * np.exp(-((e - .80) / .12) ** 2))
    a = w[:, None] * v[None]; r = rho[:, None] + N[:, 0:1] * off; X = np.stack([r * np.cos(a), r * np.sin(a), zz[:, None] + N[:, 1:2] * off], -1); n = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    t = th * ((1 - .30 * u ** 2) * np.sqrt(1 - np.clip((u - .92) / .08, 0, 1) ** 2))[:, None, None] * np.sqrt(np.clip(1 - e ** 6, 0, 1))[None, :, None]; m = M(); m.put(k.grid((X + n * t / 2)[:, ::-1])); m.put(k.grid(X - n * t / 2)); return m


def around(m, one, n, ph=0.0, z=0.0): [m.put(one, k.move((0, 0, z), 1, ph + math.tau * i / n)) for i in range(n)]


def bowl(q, ph=0.0):
    """一层花盘：前排 n 片瓣，瓣缝后头再露一排短的；里头一层整圈的底，不漏光；盘底和柱子接上的地方一圈绞绳、一圈小瓣。原点在盘沿的高度。"""
    R, H, r, n = q['R'], q['H'], q['r'], q['n']; m = M(); h = math.pi / n; around(m, petal(R, H, r, h, .048 * R ** .5), n, ph); around(m, petal(R * .91, H * .96, r * .97, h, .040 * R ** .5, open_=.66, drop=.020 * R ** .5), n, ph + h)
    x, z, _ = spread(34); s = x < .88; m.put(lathe(np.r_[np.c_[r * .9 + (R - r) * x[s], (z[s] - 1) * H + .006], [[0, (z[s][-1] - 1) * H + .006]]], 4 * n, ph))
    m.put(ring(r * 1.12, -H, r * .20, 5 * n // 3)); around(m, petal(r * 1.75, H * .34, r * 1.04, h * .96, .012, 18, 9), n, ph + h, -H * .66); return m


def stem(z0, z1, r0, r1, seed=0):
    """两层盘之间的柱子：脚上一圈立着的瓣，身上拧着六道棱，中间略鼓，头上收细。"""
    m = M(); L = z1 - z0; t = np.linspace(0, 1, 46); r = r1 * np.interp(t, [0, .10, .30, .62, .88, 1], [1.28, 1.02, 1.34, 1.10, .92, 1.0]); r = np.convolve(np.pad(r, 3, 'edge'), np.ones(7) / 7, 'valid'); m.put(cord(np.c_[0 * t, 0 * t, z0 + L * t], r * 1.06, 6, .42 * L / r1 / 5.2, .16, 48))
    m.put(lathe([(r0, z0 - .05), (r0, z0 + .012), (r0 * .97, z0 + .024), (r0 * .84, z0 + .030), (r0 * .82, z0 + .042), (r0 * .90, z0 + .054), (r0 * .88, z0 + .068), (r1 * 1.30, z0 + .080), (r1 * 1.0, z0 + .10)], 40)); h = min(.40 * L, 1.7 * r0)
    around(m, petal(r0 * 1.12, h, r0 * .74, math.pi / 8 * .97, .085 * r0, 24, 13, .55, .10), 8, 0, z0 + .055 + h); m.put(lathe([(r0 * .72, z0 + .06), (r0 * .80, z0 + .055 + .62 * h), (r0 * .70, z0 + .055 + .80 * h), (r1 * .9, z0 + .055 + .86 * h)], 32)); return m


def bent(m, d, q):
    """平着做的浮雕贴到一瓣池壁上：x 沿着弧走，-y 朝外。"""
    V, Q, T, C = m.arrays(); a = V[:, 0] / q; r = q - V[:, 1]; W = np.c_[d + r * np.cos(a), r * np.sin(a), V[:, 2]]; g = M(); [g.add(W, F, C) for F in (Q, T) if len(F)]; return g


def post(i):
    """第 i 个小墩子的顶上。"""
    n, d, q = POOL['n'], POOL['d'], POOL['q']; st = math.pi / n; r = d * math.cos(st) + math.sqrt(q * q - (d * math.sin(st)) ** 2) - .030; b = 2 * st * (i + .5); return A(r * math.cos(b), r * math.sin(b), POOL['h'] + .024)


def basin():
    """水池：八瓣，一瓣一段车出来的弧墙，墙上三朵浮雕的焰，沿底下一串小珠；两瓣相交的地方立一根小墩子，上头能站蜡烛。"""
    n, d, q, h, w = (POOL[x] for x in ('n', 'd', 'q', 'h', 'wall')); m = M(); st = math.pi / n; cusp = d * math.cos(st) + math.sqrt(q * q - (d * math.sin(st)) ** 2); end = math.atan2(cusp * math.sin(st), cusp * math.cos(st) - d) + .22
    prof = A((q + .075, 0), (q + .075, .050), (q + .068, .062), (q + .050, .070), (q + .026, .074), (q + .022, .084), (q + .010, .092), (q, .104), (q, h - .118), (q + .010, h - .108), (q + .010, h - .096), (q + .024, h - .086), (q + .046, h - .078), (q + .060, h - .064), (q + .064, h - .044), (q + .060, h - .024), (q + .046, h - .010), (q + .024, h), (q - w + .02, h), (q - w, h - .012), (q - w, .10)); a = np.linspace(-end, end, 44)
    one = k.grid(np.stack([np.stack([d + prof[:, 0] * math.cos(t), prof[:, 0] * math.sin(t), prof[:, 1]], -1) for t in a[::-1]])); z0, H = .118, h - .118 - .104 - .028
    for x, s, ln in ((0, 1.0, 0), (-.200, .72, -.10), (.200, .72, .10)): f = lambda c: flame(.185 * s * c, H * s * c, 20, (x, z0 + H * s * (1 - c) * .36), ln); one.put(bent(k.rim(k.resample(f(1), .018), .0075, -.002, 6), d, q)); one.put(bent(k.rim(k.resample(f(.78), .018), .0035, -.001, 5), d, q)); one.put(bent(pillow(f(.56), .020 * s, .003), d, q))
    arc = lambda r, z, m: np.stack([d + r * np.cos(np.linspace(-end + .1, end - .1, m)), r * np.sin(np.linspace(-end + .1, end - .1, m)), np.full(m, z)], 1); one.put(carve.beads(arc(q + .019, h - .114, 60), .0095, .0235, 1, 8)); one.put(cord(arc(q + .031, .090, 110), .0115, 3, 20, .22, 9))      # 沿底下一串小珠，墙脚一道绞绳
    pier = M(); r = PIER; pier.put(lathe([(r * 1.62, 0), (r * 1.62, .052), (r * 1.52, .064), (r * 1.36, .070), (r * 1.30, .082), (r * 1.40, .094), (r * 1.34, .108), (r * 1.06, .118), (r, .130), (r, h - .150), (r * 1.10, h - .142), (r * 1.10, h - .128), (r * 1.0, h - .120)], 20)); pier.put(carve.capital(r, .150, 8, .5, 1.12, 20), k.move((0, 0, h - .125)))
    t = np.linspace(0, 1, 11); tip = lathe(np.r_[[[.030, 0], [.034, .010], [.022, .020]], np.c_[np.maximum(1e-4, t ** .5 * (1 - t) * .078), .024 + t * .115]], 14)
    for i in range(n): m.put(one, k.move((0, 0, 0), 1, 2 * st * i)); c = post(i); m.put(tip, k.move(c)) if i not in STUBS else None; m.put(pier, k.move(c - UP * c[2], 1, 2 * st * (i + .5)))
    m.put(lathe([(d + q * .5, .12), (0, .12)], 24)); return m


def bud():
    """顶上那只含苞的百合：六片瓣合着，尖上刚往外翻，蜡从口里冒出来。返回 (网格, 苞口多高)。"""
    m = M(); r = BOWLS[-1]['r']; z = TOP; m.put(stem(z - .02, z + .13, .085, .036)); m.put(ring(.045, z + .125, .012, 6)); o = z + .125
    m.put(lathe([(.030, 0), (.052, .03), (.076, .09), (.082, .15), (.070, .21), (.050, .25), (.040, .27), (0, .27)], 24), k.move((0, 0, o)))
    for n, r0, L, W, a0 in ((6, .030, .345, .105, 0), (6, .026, .335, .100, math.pi / 6)): leaf = carve.leaf(L, W, 27, -58, 88, 24, 13); [m.put(leaf, lambda V, i=i: k.move((0, 0, o), 1, a0 + math.tau * i / n)(V + [r0, 0, 0])) for i in range(n)]
    return m, o + .315


def stone():
    m = M(); m.put(basin()); z = POOL['level'] - .045
    for i, q in enumerate(BOWLS): m.put(stem(z, q['z'] - q['H'], (.235, .155, .105)[i], q['r'])); m.put(bowl(q, -math.pi / 2), k.move((0, 0, q['z']))); z = q['z'] - .045
    m.put(bud()[0]); return m


# ---------- 冻住的蜡 ----------
# 每一层从哪几片瓣上漫下来：(角度, 半宽, 挂多长, 纹路多深)。左前面淌得最凶，从上到下连成一路；右前面空着，看得见石头
FLOWS = dict(
    苞=[(-62, .040, .42, 1), (28, .026, .15, 1), (100, .035, .34, 1), (190, .040, .30, 1)],
    盘=[[(-3, .150, .46, 1), (66, .115, .40, 1), (92, .20, 1.0, 1), (122, .20, .72, 1), (152, .18, .50, 1), (182, .20, 1.0, 1), (212, .16, .55, 1), (242, .20, .80, 1), (270, .22, 1.0, 1), (299, .24, 1.0, 1.2), (330, .21, .78, 1.1)],
        [(-4, .14, .36, 1), (82, .15, .58, 1), (120, .14, .3, 1), (160, .16, .50, 1), (200, .16, .70, 1), (240, .16, .45, 1), (280, .18, .70, 1.1), (320, .19, .58, 1.1)],
        [(-4, .10, .26, 1), (120, .12, .40, 1), (180, .12, .30, 1), (240, .13, .54, 1), (300, .15, .42, 1)]],
    池=[(-46, .36, .52, 1.2), (-92, .30, .52, 1), (-10, .15, .30, 1), (88, .28, .52, 1), (136, .24, .30, 1), (180, .32, .52, 1), (226, .20, .34, 1)])


def feet(vol, flows, seed):
    """池沿上漫下来的蜡，落地的地方摊开一滩，厚的压着薄的，外头溅着碎的。"""
    g = rng(seed); ch = []; R = POOL['d'] + POOL['q'] + .08
    for a, hw, L, _ in flows:
        if L < .45: continue
        for th, m, out, q in ((.030, 6, .16, .62), (.055, 4, .06, .42)): puddle(vol, [(*(way(b) * (R + out * g.uniform(.2, 1.2)))[:2], hw * q * g.uniform(.7, 1.15)) for i in range(m) for b in [math.radians(a + g.uniform(-1, 1) * 15)]], th)
        for _ in range(16): b = math.radians(a + g.normal(0, 20)); q = way(b) * (R + abs(g.normal(.05, .15))); r = g.uniform(1.2, 3.6); ch.append((np.stack([q + UP * .004, q + UP * (.006 + r * .004)]), r, None, None))                           # 掉下来冻在一起的碎蜡
    return ch


def frozen(h=.0100, seed=3, flip=1):
    """flip=-1：左右反过来，空着的那一边换到左边。返回 (蜡, 烛芯, 火在哪)。"""
    side = lambda L: [(flip * a, *q) for a, *q in L]
    vol = Vol((-1.95, -1.95, -.03), (1.95, 1.95, TOP + .60), h); lv = POOL['level']; tops = [q['z'] + .014 for q in BOWLS]; bt = bud()[1]; petal_ = lambda q: (lambda a: q['R'] * (.955 + .045 * np.cos(q['n'] * a)) + .010)
    n, d, r = POOL['n'], POOL['d'], POOL['q']; st = math.pi / n; lobe = lambda a: (lambda x: d * np.cos(x) + np.sqrt(np.maximum((r + .064) ** 2 - (d * np.sin(x)) ** 2, 0)))((np.asarray(a) + st) % (2 * st) - st)
    drops = []; curtain(vol, lambda a: 0 * np.asarray(a) + .098, bt, bt - tops[2], side(FLOWS['苞']), seed, .62, .07, .018, drops=drops)
    for i in (2, 1, 0): below = tops[i - 1] if i else lv; wet = curtain(vol, petal_(BOWLS[i]), tops[i] - .004, tops[i] - below, side(FLOWS['盘'][i]), seed + 1 + i, (1.0, .92, .80)[i], (.17, .13, .09)[i], drops=drops); fill(vol, tops[i], petal_(BOWLS[i]), wet, seed + i)
    wet = curtain(vol, lobe, POOL['h'] + .004, POOL['h'], side(FLOWS['池']), seed + 9, 1.05, .20, .030); fill(vol, lv, lambda a: lobe(a) - .14, wet, seed + 7, .10, .02, .010, 0)
    g = rng(seed + 3); vol.chains([(A([0, 0, bt - .05], [.004, 0, bt - .01], [.010, .004, bt + .022]), A(5.6, 5.0, 2.6), None, None)] + [(np.stack([[x, y, z - .02], [x, y, z + (.055 if hit else .004 + .022 * g.random())]]), 100 * w * A(3.4, 1.3) * g.uniform(.8, 1.3), None, None) for x, y, z, w, hit in drops if hit or g.random() < .45], .045)
    vol.chains(feet(vol, side(FLOWS['池']), seed + 21), .03, 2.4); wk, fire = M(), []
    for i, (r, hh, lit) in STUBS.items():
        c = post(i); a, w = wax.candle(c[:2], r, hh, seed * 7 + i, z=c[2], base=1.55); vol.chains(a, .012, 1.4); wk.put(w); fire += [(*(c + UP * (hh + .035)), .115)] if lit else []
    return vol.mesh(), wk, fire


# ---------- 摆在哪 ----------
WHERE = {'左前': [((-9.6, 3.3), 1.0)], '坛左': [((-7.3, 21.3), 1.35)], '坛右': [((5.3, 21.3), 1.35), ((9.6, 33.5), .87)]}      # 左前：阶梯跟前；坛左、坛右：当中大花坛的两边；最里头右边再远远立一座小的。[(圆心, 放大几倍)]，同一行的共用一份模子
MAKE = {'左前': dict(seed=3), '坛左': dict(seed=5, h=.0125), '坛右': dict(seed=8, h=.0125, flip=-1)}


def turn_to(c): return math.atan2(-c[0], c[1] + p.D)             # 正面转过去对着镜头


def wax_job(n): return n, frozen(**MAKE[n])


def parts():
    import multiprocessing as mp, os
    from melt import flame_mesh
    os.environ['OMP_NUM_THREADS'] = '1'; at = {n: [here(*c, 0, turn_to(c), s) for c, s in L] for n, L in WHERE.items()}; P, fire = {'喷泉_石': Part('喷泉', [(stone(), '雕花')], sum(at.values(), []))}, []
    with mp.get_context('spawn').Pool(3) as pool:
        for n, (w, wk, fr) in pool.imap_unordered(wax_job, WHERE): P[f'喷泉_蜡_{n}'] = Part('蜡', [(w, '蜡'), (wk, '芯')], at[n]); fire += [T @ here(*f[:3], 0, f[3]) for T in at[n] for f in fr]
    P['烛焰_喷泉'] = Part('蜡', [(flame_mesh(), '火')], fire); return P
