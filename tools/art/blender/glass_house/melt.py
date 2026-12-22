"""融蜡：蜡丘（烧化的大烛）、树枝和花瓣往下滴的蜡、花坛沿上挂的蜡、坛面上堆的蜡、地上的蜡、近处一丛点着的蜡烛。
每一处都说得出从哪来：蜡丘是一支支烧塌了的大烛，顶上还留着芯；枝子和花自己在化，滴到坛面，漫过坛沿，淌到地上。
长度米，chain 的半径厘米。"""
import math, sys, numpy as np
import plan as p, kit as k, garden, wax
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, noise1, tube, flame
UP = A(0, 0, 1)


def mound(c, R, H, seed=0, tiers=5, h=None, squash=1.0, foot=1.35, tight=1.0, pitch=1.0):
    """一堆烧塌的大烛：一层层帽子叠着，每层边上一圈圆头的蜡指，越往下越宽，最底下像根一样散开。pitch：蜡指排多密，越小越细（离镜头近的要细）。返回 (蜡, 芯)。"""
    g = rng(seed * 31 + 7); ch = []; c = A(c[0], c[1], c[2] if len(c) > 2 else 0); f = lambda a, r, z: c + np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a) * squash, z), -1); n12 = np.linspace(0, 1, 12)
    zt = H * np.interp(np.linspace(0, 1, tiers), [0, .25, .5, .75, 1], [1.0, .87, .69, .48, .27]); rt = R * np.interp(np.linspace(0, 1, tiers), [0, .25, .5, .75, 1], [.25, .43, .62, .81, .97]); z = np.linspace(-.05, H * .95, 16); ch.append((c + np.c_[0 * z, 0 * z, z], 86 * np.interp(z, zt[::-1] - .06 * H, rt[::-1]), None, None))
    for j in range(tiers):
        r, z1 = rt[j], zt[j]; gap = z1 - (zt[j + 1] if j < tiers - 1 else 0); n = max(9, int(round(math.tau * r / (.135 + .045 * R) / pitch))); w0 = 100 * math.pi * r / n
        ch.append((np.stack([c + [0, 0, z1 - .16 * H], c + [0, 0, z1 - .055 * H]]), np.array([r * 88, r * 66]), None, None))                       # 这一层的帽子
        for i in range(n):
            a = math.tau * (i + .5 * (j % 2) + g.uniform(-.20, .20)) / n; L = gap * (g.choice([g.uniform(.45, 1.1), g.uniform(1.1, 1.9)], p=[.7, .3]) if j < tiers - 1 else g.uniform(.80, 1.0)); q = g.uniform(.93, 1.10); w = w0 * g.uniform(.92, 1.55) * tight; bot = max(.03, z1 - .11 * H - L); b = a + g.normal(0, .035)
            P = curve(np.stack([f(a, r * .50, z1 - .02 * H), f(a, r * q * .84, z1 - .045 * H), f(a, r * q, z1 - .10 * H), f(b, r * q * 1.035, (z1 - .10 * H + bot) / 2), f(b, r * q * 1.06, bot)]), 12); ch.append((P, w * np.interp(n12, [0, .35, .62, .90, 1], [.80, 1.0, .84, 1.04, .80]), None, None))
            if g.random() < .38: q2 = P[g.integers(7, 12)] + (f(b, 1, 0) - c) * w * .004; ch.append(k.drip(q2, max(.05, min(L * g.uniform(.3, .8), q2[2] - c[2] - .02)), w * .42, seed * 91 + i + j * 40, sway=.01))
    n = int(math.tau * R / (.15 + .06 * R))                                                                                 # 脚下散开的蜡根
    for i in range(n):
        a = math.tau * (i + g.uniform(-.3, .3)) / n; L = R * foot * g.uniform(.88, 1.20); P = curve(np.stack([f(a, R * .84, zt[-1] * .62), f(a, R * .99, zt[-1] * .24), f(a + g.uniform(-.08, .08), R * 1.10, .06), f(a + g.uniform(-.14, .14), L, .012)]), 12); ch.append((P, 100 * R * g.uniform(.062, .10) * np.linspace(1.15, .60, 12), None, None))
    for i in range(int(n * 1.4)): a, q = g.uniform(0, math.tau), R * foot * g.uniform(.92, 1.28); rr = R ** .6 * g.uniform(2.4, 6.0); ch.append((np.stack([f(a, q, .0), f(a, q + .01, .012)]), rr, rr * .62, A(math.cos(a), math.sin(a), 0)))                                    # 溅出来的蜡疙瘩
    wk = tube(curve(np.stack([c + [0, 0, H * .97], c + [.01, 0, H + .05 * R ** .5 + .03], c + [.05, .01, H + .12 * R ** .5 + .06]]), 7), np.linspace(.024, .013, 7) * (.7 + .3 * R), 6); return mesh(ch, h or max(.018, .016 * R), (2.2 + 1.6 * R) * tight ** 2 * pitch), wk


def mesh(ch, h, kk=3.0):
    """h 米：网格多细。太细的蜡撑到抓得住，免得断成一截一截。"""
    q = h * 100; lo = q * .66; return k.simplify(k.wax([(P, np.maximum(r, lo), None if r2 is None else np.maximum(r2, lo), s) for P, r, r2, s in ch], h=q, k=kk), .34)


# 蜡丘：(圆心, 半径, 高, 层数)
MOUNDS = {'左前': ((-10.45, 4.55), 1.22, 3.15, 7), '坛左': ((-7.55, 25.0), 1.55, 4.25, 7), '坛右': ((5.75, 25.0), 1.60, 4.35, 7), '右后': ((12.0, 9.4), 1.25, 3.3, 7), '里右': ((10.2, 34.0), 1.10, 2.8, 4), '里左': ((-12.0, 33.0), .95, 2.2, 4)}


# ---------- 树和花 ----------
def on_limbs(name, seed=0):
    """枝子上头裹一层，底下一串串往下滴。每根枝一块网格，拼在一起。"""
    g = rng(seed + 3); big = name == '中'; out = M(); u = 1.0 if big else .56; floor = garden.BIG['h'] if big else garden.SML['h']; c, rim = (garden.BIG['c'], garden.BIG['r']) if big else (garden.SML['c'], garden.SML['r'])
    for i, (P, R, n) in enumerate(garden.bones(name)):
        if n < 2: continue
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; ch = []; a = noise1(s / (1.5 * u), seed * 9 + i) * .7 + noise1(s / (.5 * u), seed * 5 + i) * .3; on = a > (-.05 if i else .25); on &= s > (.18 if i else .45) * L; T = unit(np.gradient(P, axis=0)); flat = 1 - np.abs(T[:, 2])
        j = 0
        while j < len(P):
            if not on[j]: j += 1; continue
            e = j
            while e < len(P) and on[e]: e += 1
            if e - j > 3: w = np.arange(j, e); f = .55 + .45 * np.sin(np.linspace(0, math.pi, e - j)); r = np.minimum(100 * R[w], 26 * u) * f; ch.append((P[w] + UP * (R[w] * .55)[:, None], r * 1.02 + 2 * u, r * .55 + 1.5 * u, np.cross(T[w], UP) + 1e-6))
            j = e
        x = .15 * L if i else .5 * L
        while x < L:
            j = min(len(P) - 1, np.searchsorted(s, x)); x += u * g.uniform(.13, .42) * (1.0 if flat[j] > .35 else 1.8)
            if not on[j]: continue
            q = P[j] + unit(np.cross(T[j], UP) + 1e-6) * R[j] * g.uniform(-.75, .75) - UP * R[j] * .35; under = floor if np.hypot(*(q[:2] - c)) < rim else 0; ln = min(u * (.35 + 2.6 * g.random() ** 2.3) * (.6 + .4 * flat[j]), max(.1, q[2] - under - .02)); ch.append(k.drip(q, ln, u * g.uniform(3.4, 7.0), seed * 77 + i * 60 + j, sway=.012, n=12))
            if g.random() < .35: ch.append(k.drip(q + unit(T[j]) * u * g.uniform(-.09, .09), ln * g.uniform(.3, .75), u * g.uniform(3.0, 5.0), seed * 78 + i * 60 + j, sway=.012, n=10))
        if ch: out.put(mesh(ch, .030 if big else .018, 3.4 if big else 2.0))
    return out


def on_flowers(name, seed=0):
    """花瓣边上挂下来的蜡：瓣尖一根长的，瓣边几根短的，花心底下再垂一股帘子。"""
    g = rng(seed + 11); big = name == '中'; out = M(); u = 1.0 if big else .56; floor = garden.BIG['h'] if big else garden.SML['h']
    for i, (c, E, D, o) in enumerate(garden.flowers(name)):
        ch = []; n = 22
        for j in range(n):
            a = math.tau * (j + g.uniform(-.4, .4)) / n; e = E[0] * math.cos(a) + E[1] * math.sin(a); low = -e[2]
            if low < -.25 and g.random() < .75: continue
            q = c + e * D * g.uniform(.20, .46) - E[2] * D * g.uniform(.02, .10); room = max(.12, q[2] - floor - .02); ln = min(room, u * (.35 + (2.9 if low > .2 else 1.1) * g.random() ** 1.7)); ch.append(k.drip(q, ln, u * g.uniform(3.2, 7.2), seed * 57 + i * 40 + j, sway=.014, n=12))
        for j in range(5):                                                                                                  # 先是几片宽的，底下再分成几根
            x = (j - 2) / 2 * g.uniform(.8, 1.2); q = c - E[2] * D * g.uniform(.06, .14) + E[0] * x * D * .30 - UP * D * .10; room = max(.15, q[2] - floor - .05); L = min(room * .8, u * g.uniform(.45, 1.5)); v = np.linspace(0, 1, 9); w = u * g.uniform(10, 19); ch.append((q - UP * (L * v)[:, None] + E[0] * (.03 * u * noise1(v * 2, seed + j + i * 9))[:, None], w * (1 - .45 * v) * np.r_[np.ones(7), .88, .62], u * 4.6 * (1 - .3 * v), E[0]))
            for s in range(3): q2 = q - UP * L * g.uniform(.6, .95) + E[0] * w * .008 * (s - 1) * g.uniform(.5, .9); ch.append(k.drip(q2, min(max(.1, q2[2] - floor - .02), u * g.uniform(.25, 1.7)), u * g.uniform(3.4, 5.6), seed * 53 + i * 40 + j * 3 + s, sway=.012, n=11))
        if E[2][1] < 0 and o > .85:                                                                                         # 朝镜头的花，身后化成一挂瀑布：上头连成一片，底下散成一根根
            back = c - E[2] * D * .20 - UP * D * .10; ch.append((np.stack([back - E[0] * D * .20, back + E[0] * D * .20]), 100 * D * .15, 100 * D * .11, E[1])); nn = g.integers(5, 8)
            for j in range(nn):
                x = (j - (nn - 1) / 2) / nn * 2; q = back + E[0] * x * D * .34 + A(0, g.normal(0, .05) * D, -.06 * D); room = max(.2, q[2] - floor - .03); L = min(room, u * g.uniform(1.1, 3.6) * (1 - .45 * abs(x))); v = np.linspace(0, 1, 14); w = u * g.uniform(8.5, 15); sway = np.c_[.05 * u * noise1(v * 2.2, seed + j + i * 13), .04 * u * noise1(v * 2.2 + 7, seed + j + i * 17), 0 * v]; ch.append((q - UP * (L * v)[:, None] + sway, w * np.interp(v, [0, .25, .6, .88, 1], [1.15, 1.0, .74, .62, .42]), w * .72 * np.interp(v, [0, .6, 1], [1, .8, .5]), E[0]))
                for s2 in range(g.integers(2, 4)): y = g.uniform(.35, .9); q2 = q - UP * L * y + E[0] * w * .009 * g.choice([-1, 1]) * g.uniform(.4, 1); ch.append(k.drip(q2, min(max(.1, q2[2] - floor - .02), u * g.uniform(.3, 1.3)), u * g.uniform(3.6, 6.4), seed * 61 + i * 50 + j * 4 + s2, sway=.012, n=11))
        for j in range(7): x = (j - 3) / 3; q = c - E[2] * D * .16 + E[0] * x * D * .22 - UP * D * .06; room = max(.12, q[2] - floor - .02); ch.append(k.drip(q, min(room, u * g.uniform(1.0, 3.4) * (1 - .4 * abs(x))), u * g.uniform(5.0, 9.5), seed * 59 + i * 40 + j, sway=.012, n=12))
        out.put(mesh(ch, .030 if big else .018, 4.0 if big else 2.4))
    return out


def fringe(P, O, u, drop, seed=0, gap=1.5):
    """漫过坛沿的蜡：一伙一伙的，每伙中间长两边短，根上连成一片，底下散成几根。P 坛沿的折线，O 朝外的方向，drop 最长挂多长。"""
    g = rng(seed * 17 + 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda x, Q: np.stack([np.interp(x, s, Q[:, i]) for i in range(3)], -1); ch = []; x = g.uniform(.2, gap) * u
    while x < s[-1] - .3 * u:
        n = g.integers(3, 10); w = u * g.uniform(.095, .14); L0 = drop * g.uniform(.35, 1.0); half = n * w / 2; e = np.linspace(x - half * 1.05, x + half * 1.05, max(6, n * 2)); e = np.clip(e, 0, s[-1]); q, o = at(e, P), unit(at(e, O)); hump = np.sin(np.linspace(.15, math.pi - .15, len(e))) ** .6; ch.append((q - o * u * .16 + UP * u * .02, u * 17 * hump, u * 5.5 * hump, o)); ch.append((q + o * u * .02 - UP * u * .03, u * 6.6 * hump + 1, None, None))
        for i in range(n):
            f = (i + .5) / n * 2 - 1; y = np.clip(x + f * half + g.normal(0, .02) * u, 0, s[-1]); q, o = at(y, P), unit(at(y, O)); L = L0 * (1 - .72 * abs(f + g.uniform(-.25, .25)) ** 1.3).clip(.12) * g.uniform(.6, 1.15); L = min(L, drop); r = u * g.uniform(4.2, 7.6); v = np.linspace(0, 1, 12); X = q + o * u * (.045 + .01 * noise1(v * 4, seed + i))[:, None] - UP * (L * v)[:, None]; ch.append((X, r * np.interp(v, [0, .3, .75, .93, 1], [1.25, 1.0, .72, 1.05, .75]), None, None))
        x += half * 2 + u * gap * g.uniform(.25, 1.7)
    return ch


def bed(name, seed=0):
    """坛面上堆的碎蜡，和漫过坛沿挂下来的蜡。"""
    q = garden.BIG if name == '中' else garden.SML; big = name == '中'; u = 1.0 if big else .56; g = rng(seed + 21); c, r, h = q['c'], q['r'], q['h']; ch = []; P0, R0, _ = garden.bones(name)[0]; i = int(np.argmin(np.abs(P0[:, 2] - h))); t, tr = P0[i, :2], R0[i]
    def blob(o, b, L, rr, fl): x = np.linspace(-.97, .97, 7); w = np.sqrt(1 - x * x); ch.append((o + A(math.cos(b), math.sin(b), 0) * (x * (rr / 100 + L))[:, None], rr * w, rr * fl * w, A(-math.sin(b), math.cos(b), 0)))          # 一滴摊开的蜡：两头收圆的扁片
    for i in range(90 if big else 80):                                                                                      # 树脚下一滩，边上一舌一舌的
        a = g.uniform(0, math.tau); s = tr * (.85 + 1.15 * g.uniform(0, 1)); o = A(*(t + s * A(math.cos(a), math.sin(a)))); rr = u * g.uniform(16, 34); blob(A(*o, h + .05 * u), a, u * g.uniform(.02, .30), rr, g.uniform(.20, .32)) if np.hypot(*(o - c)) < r - .1 else None
    for i in range(210 if big else 170):                                                                                    # 滴落的蜡点，大小不一，扁的
        a = g.uniform(0, math.tau); s = (r + .06) * g.uniform(0, 1) ** .5; rr = u * min(26, 6 + 6 * g.exponential(1.0)); blob(A(c[0] + s * math.cos(a), c[1] + s * math.sin(a), h + .01), g.uniform(0, math.tau), rr * g.uniform(.000, .006), rr, g.uniform(.26, .48))
    for i in range(150 if big else 120):                                                                                    # 坛沿里侧堆起来的一圈，高高低低
        a = g.uniform(0, math.tau); s = r * (g.uniform(.86, 1.045) if big else g.uniform(.84, 1.06)); blob(A(c[0] + s * math.cos(a), c[1] + s * math.sin(a), h + .02 * u), a + math.pi / 2 + g.normal(0, .5), u * g.uniform(0, .16), u * g.uniform(13, 30), g.uniform(.55, .95))
    e = np.linspace(0, math.tau, 60); ch += [((np.c_[c[0] + (r + .05) * np.cos(e), c[1] + (r + .05) * np.sin(e), 0 * e + h + .01]), u * 22, u * 5, np.c_[np.cos(e), np.sin(e), 0 * e])]
    out = M().put(mesh(ch, .036 if big else .021, 3.6 if big else 2.2)); s = h / 2.45; R = r + .39 * s; e = np.linspace(0, math.tau, 240 if big else 160); P = np.c_[c[0] + R * np.cos(e), c[1] + R * np.sin(e), 0 * e + h - .06 * s]; O = np.c_[np.cos(e), np.sin(e), 0 * e]
    for a, b in zip(range(0, len(P), 40), range(41, len(P) + 41, 40)): out.put(mesh(fringe(P[a:b], O[a:b], u, h * (.72 if big else .92), seed + a, 1.7 if big else 1.0), .026 if big else .016, 3.0 if big else 2.0))
    return out


def spill(seed=0):
    """右边花坛脚下漫出来的一圈蜡。"""
    q = garden.SML; g = rng(seed + 31); ch = []; c, r = q['c'], q['r'] + .40
    for i in range(260): a = g.uniform(0, math.tau); s = r + abs(g.normal(0, .24)) + .02; rr = g.uniform(5, 15) * math.exp(-(s - r) * 1.7); o = A(c[0] + s * math.cos(a), c[1] + s * math.sin(a), .012); d = A(math.cos(a), math.sin(a), 0) * rr * .02; ch.append((np.stack([o - d, o + d]), rr * 1.5, rr * .62, A(-math.sin(a), math.cos(a), 0)))
    return mesh(ch, .024, 3.4)


# ---------- 近处 ----------
def cluster(seed=0):
    """右前角一丛点着的蜡烛，站在一大滩蜡上；身后是一堆高过人的蜡丘，只露半边。返回 (蜡, 芯, 火)。"""
    g = rng(seed + 41); ch = []; wk, fire = M(), M(); Y = -7.45; d = Y + p.D; L = [(1262, 652, 10.5, 0), (1318, 650, 10.5, .25), (1240, 678, 9.5, -.15), (1212, 692, 7, -.05), (1181, 712, 6, .05), (1300, 716, 7.5, -.55), (1286, 672, 8, .6), (1201, 707, 6, .35), (1226, 706, 6, .45), (1335, 690, 8, -.35), (1214, 716, 5.5, -.35), (1276, 700, 6, -.4), (1250, 716, 5, -.5)]
    for i, (x, y, r, dy) in enumerate(L):
        q = p.world(x, y, Y + dy); rr = r * (d + dy) / p.F * 100; a, w = wax.candle((q[0], q[1]), rr, max(.06, q[2]), seed + i, base=1.7); ch += a; wk.put(w)
        if i in (0, 1, 2, 3, 4, 5, 7): put_flame(fire, A(q[0], q[1], q[2] + .035), .105 + .07 * rr / 9)
    for i in range(150): a = g.uniform(0, math.tau); s = g.uniform(0, 1) ** .6; o = A(5.05 + 1.95 * s * math.cos(a), Y + .05 + 1.05 * s * math.sin(a), .0); rr = g.uniform(4, 11) * (1.15 - .75 * s); e = A(math.cos(a), math.sin(a), 0) * rr * .02; ch.append((np.stack([o - e, o + e]), rr * 1.5, rr * .75, A(-math.sin(a), math.cos(a), 0)))
    return mesh(ch, .012, 1.8), wk, fire


def put_flame(m, o, h):
    """一朵烛焰：立体的，不是片。"""
    t = np.linspace(0, 1, 14); f = t ** .5 * (1 - t) ** 1.0; f = f / f.max() * h * .17; m.put(k.lathe(np.c_[np.maximum(f, 1e-4), t * h], 10), k.move(o))


def small(seed=0):
    """细蜡烛群：左前蜡丘脚边、阶梯根上、花坛边、台地脚下，三五支一伙。返回 (蜡, 芯, 火)。"""
    g = rng(seed + 51); out, wk, fire = M(), M(), M()
    for x, y, n, s, lit in ((-8.85, 4.75, 6, 1.0, 2), (-11.75, 5.6, 3, 1.1, 0), (6.35, 6.0, 6, 1.0, 2), (-5.6, 8.6, 5, 1.0, 1), (-8.9, 23.2, 5, 1.8, 1), (7.4, 23.4, 5, 1.8, 1), (11.0, 32.0, 5, 1.9, 0), (-13.6, 26.5, 6, 1.8, 1), (13.2, 25.0, 5, 1.8, 0)):
        ch = []
        for i in range(n): r = g.uniform(2.6, 5.2) * s; h = g.uniform(.16, .75) * s; q = A(x + g.normal(0, .26) * s, y + g.normal(0, .22) * s); a, w = wax.candle(q, r, h, seed + i + int(abs(x) * 10), base=2.0); ch += a; wk.put(w); put_flame(fire, A(*q, h + .03 * s), .13 * s) if i < lit else None
        out.put(mesh(ch, .010 * s + .004, 1.6 * s))
    return out, wk, fire


JOBS = {**{'蜡丘_' + n: (lambda n=n, q=q, i=i: mound(q[0], q[1], q[2], i + 1, q[3])) for i, (n, q) in enumerate(MOUNDS.items())}, '蜡丘_右前': lambda: mound((6.55, -6.5), 1.55, 3.75, 9, 8, .017, tight=.95, pitch=.60), '枝蜡_中': lambda: (on_limbs('中', 1),), '枝蜡_右': lambda: (on_limbs('右', 2),), '花蜡_中': lambda: (on_flowers('中', 1),), '花蜡_右': lambda: (on_flowers('右', 2),),
        '坛蜡_中': lambda: (bed('中', 1),), '坛蜡_右': lambda: (bed('右', 2),), '坛脚蜡': lambda: (spill(),), '近处蜡烛': cluster, '细蜡烛': small}


def job(n): return n, JOBS[n]()


def parts():
    import multiprocessing as mp, os
    os.environ['OMP_NUM_THREADS'] = '1'; P = {}
    with mp.get_context('spawn').Pool(4) as pool:
        for n, r in pool.imap_unordered(job, sorted(JOBS, key=lambda n: -('中' in n) - ('枝' in n)), chunksize=1): P[n] = Part('蜡', [(m, x) for m, x in zip(r, ('蜡', '芯', '火')) if m.V])
    return P
