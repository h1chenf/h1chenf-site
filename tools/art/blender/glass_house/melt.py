"""融蜡：蜡丘（烧化的大烛）、树枝和花瓣往下滴的蜡、花坛沿上挂的蜡、坛面上堆的蜡、地上的蜡、近处一丛点着的蜡烛。
每一处都说得出从哪来：蜡丘是一支支烧塌了的大烛，顶上还留着芯；枝子和花自己在化，滴到坛面，漫过坛沿，淌到地上。
长度米，chain 的半径厘米。"""
import math, sys, numpy as np
import plan as p, kit as k, garden, lily, wax
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, noise1, tube, flame
UP = A(0, 0, 1)


def heap(c, R, H, seed=0, tiers=5, squash=1.0, foot=1.35, tight=1.0, pitch=1.0):
    """一支烧塌的大烛：一层层帽子叠着，每层边上一圈圆头的蜡指，越往下越宽，最底下像根一样散开。pitch：蜡指排多密，越小越细（离镜头近的要细）。返回 (蜡的链, 芯)。"""
    g = rng(seed * 31 + 7); ch = []; c = A(c[0], c[1], c[2] if len(c) > 2 else 0); f = lambda a, r, z: c + np.stack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a) * squash, z), -1); n12 = np.linspace(0, 1, 12)
    zt = H * np.interp(np.linspace(0, 1, tiers), [0, .25, .5, .75, 1], [1.0, .87, .69, .48, .27]); rt = R * np.interp(np.linspace(0, 1, tiers), [0, .25, .5, .75, 1], [.25, .43, .62, .81, .97]); z = np.linspace(-.05, H * .95, 16); ch.append((c + np.c_[0 * z, 0 * z, z], 86 * np.interp(z, zt[::-1] - .06 * H, rt[::-1]), None, None))
    for j in range(tiers):
        r, z1 = rt[j], zt[j]; gap = z1 - (zt[j + 1] if j < tiers - 1 else 0); n = max(9, int(round(math.tau * r / (.115 + .035 * R) / pitch))); w0 = 100 * math.pi * r / n
        ch.append((np.stack([c + [0, 0, z1 - .16 * H], c + [0, 0, z1 - .055 * H]]), np.array([r * 88, r * 66]), None, None))                       # 这一层的帽子
        for i in range(n):
            a = math.tau * (i + .5 * (j % 2) + g.uniform(-.20, .20)) / n; L = gap * (g.choice([g.uniform(.45, 1.1), g.uniform(1.1, 1.9)], p=[.7, .3]) if j < tiers - 1 else g.uniform(.80, 1.0)); q = g.uniform(.93, 1.10); w = w0 * float(np.clip(1.12 * math.exp(g.normal(0, .30)), .55, 1.75)) * tight; bot = max(.03, z1 - .11 * H - L); b = a + g.normal(0, .035)
            P = curve(np.stack([f(a, r * .50, z1 - .02 * H), f(a, r * q * .84, z1 - .045 * H), f(a, r * q, z1 - .10 * H), f(b, r * q * 1.035, (z1 - .10 * H + bot) / 2), f(b, r * q * 1.06, bot)]), 12); ch.append((P, w * np.interp(n12, [0, .30, .60, .88, 1], [.95, 1.0, .74, .80, .52]), None, None))
            for _ in range(g.integers(1, 4)): t0 = int(g.integers(1, 7)); q3 = P[t0:] + (f(b, 1, 0) - c) * (w * np.interp(n12[t0:], [0, .35, .62, .90, 1], [.80, 1.0, .84, 1.04, .80]) * .0088)[:, None] + A(-math.sin(b), math.cos(b), 0) * w * .0055 * g.uniform(-1, 1); m3 = len(q3); ch.append((q3[:max(3, int(m3 * g.uniform(.45, 1)))], w * g.uniform(.16, .30), None, None))          # 蜡指上又淌过几道细的
            if g.random() < .55: q2 = P[g.integers(7, 12)] + (f(b, 1, 0) - c) * w * .004; ch.append(k.drip(q2, max(.05, min(L * g.uniform(.3, .8), q2[2] - c[2] - .02)), w * .42, seed * 91 + i + j * 40, sway=.01))
    for q, m1 in ((foot * 1.02, 15), (foot * .84, 13)): ch += wax.pool(c, R * q, seed * 3 + m1, m1, R * 4.6 + 1.2, squash, c[2] + .012 + (.03 * R if m1 == 13 else 0), m1 == 15, 1)                   # 脚下摊开的两层
    wk = tube(curve(np.stack([c + [0, 0, H * .97], c + [.01, 0, H + .05 * R ** .5 + .03], c + [.05, .01, H + .12 * R ** .5 + .06]]), 7), np.linspace(.024, .013, 7) * (.7 + .3 * R), 6); wk = M().put(wk)
    for i in range(int(3 + 4 * R)):                                                                                         # 陷在蜡里的残烛，露半截
        j = int(g.integers(0, tiers - 1)); a = g.uniform(0, math.tau); q = f(a, rt[j] * g.uniform(.80, 1.02), zt[j] - .10 * H); w0 = g.uniform(3.4, 6.5) * (.55 + .45 * R) * (.6 + .4 * pitch); h0 = g.uniform(.12, .34) * (.5 + .5 * R); a1, w1 = wax.candle((0, 0), w0, h0 + .06 * H, seed * 7 + i, base=0); T = k.move(q); ch += [(T(np.asarray(X, float)), r, r2, sd) for X, r, r2, sd in a1]; wk.put(w1, T)
    return ch, wk


def mesh(ch, h, kk=3.0):
    """h 米：网格多细。太细的蜡撑到抓得住，免得断成一截一截；相邻两点粗细差得比隔的还远，隐式体会冒出方块，先压平。"""
    q = h * 100; lo = q * .66
    def tame(P, r):
        r = np.maximum(np.broadcast_to(np.asarray(r, float), (len(P),)).copy(), lo); l = np.linalg.norm(np.diff(P, axis=0), axis=1) * 85
        for i in range(1, len(r)): r[i] = min(r[i], r[i - 1] + l[i - 1])
        for i in range(len(r) - 2, -1, -1): r[i] = min(r[i], r[i + 1] + l[i])
        return r
    return k.simplify(k.wax([(P, tame(np.asarray(P, float), r), None if r2 is None else tame(np.asarray(P, float), r2), s) for P, r, r2, s in ch], h=q, k=kk), .34)


def only(m, near=None, tol=.05, crumb=.32):
    """去掉飘着的零碎。隐式体化成网格后会剩几粒小岛：不到 crumb 米、又不在地上的都不要。给了 near（一堆点），就只留挨着它们的那几块。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    V, _, F, C = m.arrays(); n, l = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V), len(V))), directed=False); ok = np.zeros(n, bool)
    if near is None: lo, hi = np.full((n, 3), 9e9), np.full((n, 3), -9e9); np.minimum.at(lo, l, V); np.maximum.at(hi, l, V); ok = (np.linalg.norm(hi - lo, axis=1) > crumb) | (lo[:, 2] < .05)
    else: ok[l[cKDTree(near).query(V, distance_upper_bound=tol)[0] < tol]] = True
    q = ok[l]; return M().add(V[q], (np.cumsum(q) - 1)[F[q[F[:, 0]]]], C[q])


# 蜡丘：(圆心, [一支支大烛：(偏右, 偏里, 半径, 高)], 网格多细, 蜡指排多密)。几支高矮不一的挤在一起，烧化了连成一堆
MOUNDS = {'左前': ((-10.45, 4.55), [(0, 0, 1.08, 3.15), (.66, -.34, .62, 1.62), (-.72, .20, .70, 2.20), (.22, .70, .62, 2.45)], .0135, .82), '坛左': ((-7.55, 25.0), [(0, 0, 1.30, 4.25), (.98, -.45, .80, 2.35), (-.95, -.10, .88, 3.05)], .020, .85), '坛右': ((5.75, 25.0), [(0, 0, 1.35, 4.35), (-1.0, -.42, .82, 2.20), (.98, .05, .90, 3.15)], .020, .85),
          '右后': ((12.0, 9.4), [(0, 0, 1.12, 3.3), (-.75, -.42, .70, 1.95)], .0155, .85), '里右': ((10.2, 34.0), [(0, 0, 1.0, 2.8), (-.7, -.2, .62, 1.7)], .022, 1.0), '里左': ((-12.0, 33.0), [(0, 0, .88, 2.2), (.62, -.2, .55, 1.3)], .022, 1.0), '右前': ((6.55, -6.5), [(0, 0, 1.46, 3.75), (-.98, .42, .80, 2.30), (.7, -.7, .8, 2.7)], .0135, .68)}


def mound(name, seed):
    """一堆蜡丘：每支大烛单独做，再拼到一起；网格各算各的，省内存。返回 (蜡, 芯)。"""
    c, L, h, pitch = MOUNDS[name]; m, wk = M(), M(); ch = []
    for i, (dx, dy, R, H) in enumerate(L): a, w = heap((c[0] + dx, c[1] + dy), R, H, seed * 5 + i, max(4, int(round(H * 2.35))), foot=1.30, pitch=pitch); ch += a; wk.put(w)
    return only(mesh(ch, h, (1.6 + 1.1 * L[0][2]) * pitch)), wk


# ---------- 树和花 ----------
def on_limbs(name, seed=0):
    """枝子上头裹一层，底下一串串往下滴。每根枝一块网格，拼在一起。"""
    g = rng(seed + 3); big = name == '中'; out = M(); u = 1.0 if big else .56; floor = garden.BIG['h'] if big else garden.SML['h']; c, rim = (garden.BIG['c'], garden.BIG['r']) if big else (garden.SML['c'], garden.SML['r'])
    for i, (P, R, n) in enumerate(garden.bones(name)):
        if n < 2: continue
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; ch = []; a = noise1(s / (1.5 * u), seed * 9 + i) * .7 + noise1(s / (.5 * u), seed * 5 + i) * .3; on = a > (-.42 if i else .25); on &= s > (.30 if i else .45) * L; T = unit(np.gradient(P, axis=0)); flat = 1 - np.abs(T[:, 2])
        j = 0
        while j < len(P):
            if not on[j]: j += 1; continue
            e = j
            while e < len(P) and on[e]: e += 1
            if e - j > 3: w = np.arange(j, e); t = np.linspace(-.97, .97, e - j); f = (1 - t ** 4) ** .5 * (1 + .16 * noise1(s[w] / (.22 * u), seed * 3 + i)) * np.clip((L - s[w]) / (9 * R[-1]), .10, 1) ** .6; ch.append((P[w] + UP * (R[w] * .34)[:, None], 100 * R[w] * 1.04 * f + .8 * u, 100 * R[w] * .84 * f + .8 * u, np.cross(T[w], UP) + 1e-6))
            j = e
        x = .15 * L if i else .5 * L
        while x < L:
            j = min(len(P) - 1, np.searchsorted(s, x)); x += u * g.uniform(.13, .42) * (1.0 if flat[j] > .35 else 1.8)
            if not on[j]: continue
            q = P[j] + unit(np.cross(T[j], UP) + 1e-6) * R[j] * g.uniform(-.75, .75) - UP * R[j] * .35; under = floor if np.hypot(*(q[:2] - c)) < rim else 0; ln = min(u * (.35 + 2.6 * g.random() ** 2.3) * (.6 + .4 * flat[j]), max(.1, q[2] - under - .02)); ch.append(k.drip(q, ln, u * g.uniform(3.4, 7.0), seed * 77 + i * 60 + j, sway=.012, n=12))
            if g.random() < .35: ch.append(k.drip(q + unit(T[j]) * u * g.uniform(-.09, .09), ln * g.uniform(.3, .75), u * g.uniform(3.0, 5.0), seed * 78 + i * 60 + j, sway=.012, n=10))
        if ch: out.put(mesh(ch, .026 if big else .012, 3.0 if big else 1.6))
    return out


def on_trunk(name, seed=0):
    """花底下化掉的蜡顺着树干往下淌：一股几道并着走，长短不齐，走到根上散开，和坛面那一滩连上。"""
    g = rng(seed + 17); big = name == '中'; u = 1.0 if big else .56; P, R, _ = garden.bones(name)[0]; T, U, W = garden.frames(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; m0 = R.max(); h = (garden.BIG if big else garden.SML)['h']; s0 = np.interp(h, P[:, 2], s); at = lambda q, X: np.stack([np.interp(q, s, X[:, i]) for i in range(3)], -1); out = M(); fr = math.atan2(-W[4, 1], -U[4, 1])      # fr：朝镜头那一面在哪个角
    skin = lambda q: np.interp(q, s, R) * 1.0 + R[0] * .40 * np.exp(-q / (m0 * 1.15))
    def S(p0, t, off): q = np.maximum(s0 - .05, np.asarray(-np.asarray(t, float))); r = skin(q); p0, q, r, off = np.broadcast_arrays(np.asarray(p0, float), q, r, off); a = fr + p0 / R[0] + .30 * (q - s0) / m0; return at(q, P) + ((r + off) * np.cos(a))[..., None] * at(q, U) + ((r + off) * np.sin(a))[..., None] * at(q, W)
    for j in range(15): p0 = R[0] * (g.uniform(-1.25, 1.25) if j < 11 else g.uniform(1.6, 4.4)); top = s0 + u * g.uniform(1.6, 4.4) * (1 if j < 11 else .8); L = (top - s0) * (g.uniform(.45, .85) if g.random() < .4 else 1.04); out.put(mesh([(P2, np.r_[np.broadcast_to(w, len(P2))[:5] * [.30, .55, .78, .92, .98], np.broadcast_to(w, len(P2))[5:]], r2, sd) for P2, w, r2, sd in wax.flow(S, p0, int(g.integers(3, 8)), -top, L, u * g.uniform(3.2, 5.2), seed * 31 + j, 1.15, .4)], .026 if big else .0125, 2.4 if big else 1.4))      # 起头收细，像从缝里渗出来的，不是一根平头的棍
    return only(out, garden.tree(name)[0].arrays()[0], .07 * u)                                                                # 树身后头有几处贴不上，去掉


def on_flowers(name, seed=0):
    """花在化：瓣边往下坠的地方凝成一粒，再拉成一根；朝镜头的大花身后化成一挂瀑布，上头连成一片，底下散成一根根。"""
    g = rng(seed + 11); big = name == '中'; out = M(); u = 1.0 if big else .56; q0 = garden.BIG if big else garden.SML; floor, ctr, R0 = q0['h'], q0['c'], q0['r']; Y0 = garden.limbs(name)[0]; F = lily.flowers(name, Y0); room = lambda q: max(.10, q[2] - (floor if np.hypot(*(q[:2] - ctr)) < R0 + .1 else 0) - .02)
    for i, ((c, E, D, o, lod), rims) in enumerate(zip(F, lily.rims(name, Y0))):
        ch = []; main = i < len(lily.FLOWERS[name])
        for e in rims:                                                                                                       # 每片瓣的边：越低越容易坠
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; n = 16; q = np.stack([np.interp(np.linspace(0, s[-1], n * 2 + 1), s, e[:, a]) for a in range(3)], 1); lo = [j for j in range(1, 2 * n) if q[j, 2] <= q[j - 1, 2] and q[j, 2] <= q[j + 1, 2]]; lo += [int(x) for x in g.integers(2, 2 * n - 1, 2)]
            for j in lo[:4]:
                if g.random() > (.85 if main else .6): continue
                r = D * g.uniform(1.0, 1.9); L = min(room(q[j]), D * (.06 + .50 * g.random() ** 2.4)); x = np.linspace(-.96, .96, 7); w = np.stack([np.interp(np.clip(s[-1] * j / (2 * n) + x * D * .085, 0, s[-1]), s, e[:, a]) for a in range(3)], 1); ch.append((w - UP * r * .002, r * .62 * np.sqrt(1 - x * x), None, None))
                ch.append(k.drip(q[j] - UP * r * .002, L, r, seed * 57 + i * 40 + j, sway=.012, n=11))
        if E[2][1] < 0 and o > .85 and main:
            back = c - E[2] * D * .20 - UP * D * .10; nn = g.integers(8, 13)
            for j in range(9): x = (j - 4) / 4 + g.normal(0, .08); t = np.linspace(-.96, .96, 6); w = np.sqrt(1 - t * t); b = g.normal(0, .5); o2 = back + E[0] * x * D * .30 + A(0, g.normal(0, .03) * D, D * (.03 - .10 * x * x + g.normal(0, .03))); ch.append((o2 + (E[0] * math.cos(b) + UP * math.sin(b)) * (t * D * g.uniform(.07, .13))[:, None], 100 * D * g.uniform(.050, .085) * w, 100 * D * .045 * w, E[1]))      # 一团化掉的蜡，高高低低，两头收薄
            for j in range(nn):
                x = (j - (nn - 1) / 2) / nn * 2; q = back + E[0] * x * D * .33 + A(0, g.normal(0, .03) * D, -.03 * D); L = min(room(q), u * g.uniform(1.0, 3.7) * (1 - .45 * abs(x))); v = np.linspace(0, 1, 16); w = u * g.uniform(4.2, 9.5); sway = np.c_[.05 * u * noise1(v * 2.2, seed + j + i * 13), .04 * u * noise1(v * 2.2 + 7, seed + j + i * 17), 0 * v]; ch.append((q - UP * (L * v)[:, None] + sway, w * np.interp(v, [0, .07, .25, .6, .88, 1], [.55, .92, 1.0, .74, .62, .42]) * (1 + .12 * noise1(v * 7, i * 9 + j)), w * .72 * np.interp(v, [0, .6, 1], [1, .8, .5]), E[0]))
                for s2 in range(g.integers(3, 6)): y = g.uniform(.2, .85); q2 = q - UP * L * y + sway[int(round(y * 15))] + E[0] * w * .01 * np.interp(y, [0, .25, .6, .88], [.95, 1.0, .74, .62]) * g.choice([-1, 1]) * g.uniform(.35, .85); ch.append(k.drip(q2, min(room(q2), u * g.uniform(.25, 1.5)), u * g.uniform(2.6, 5.6), seed * 61 + i * 50 + j * 6 + s2, sway=.012, n=11))
        for j in range(5 if main else 2): x = (j - 2) / 2 if main else j - .5; q = c - E[2] * D * .22 + E[0] * x * D * (.20 if main else .12) - UP * D * .05; ch.append(k.drip(q, min(room(q), D * g.uniform(.4, 1.5) * (1 - .4 * abs(x))), u * g.uniform(3.6, 7.5), seed * 59 + i * 40 + j, sway=.012, n=12))
        u1, _, T, _ = lily.place(i + (0 if big else 50), c, E, D, o, lod)                                                          # 只留挨着这朵花的
        if ch: out.put(only(mesh(ch, .024 if big else (.0115 if main else .010), 3.2 if big else 1.7), u1.arrays()[0] @ T[:3, :3].T + T[:3, 3], max(.04, .035 * D)))
    return out


def beads(name):
    """枝梢上坠着的蜡珠。"""
    g = rng(77); m = M(); u = 1.0 if name == '中' else .56
    for P, R in garden.tree(name)[1]:
        if g.random() < .62: r = u * g.uniform(.020, .040); m.put(k.lathe([(0, -2.1 * r), (.62 * r, -1.75 * r), (.95 * r, -1.1 * r), (.86 * r, -.45 * r), (.42 * r, .35 * r), (.16 * r, 1.1 * r)], 8), k.move(P[-1] - UP * r * .4))
    return m


def fringe(P, O, u, drop, seed=0, gap=1.5):
    """漫过坛沿的蜡：一伙一伙的，每伙有一两根主的又粗又长，旁边是细的、短的，根上连成一片，几根还会并到一起。P 坛沿的折线，O 朝外的方向，drop 最长挂多长。"""
    g = rng(seed * 17 + 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda x, Q: np.stack([np.interp(x, s, Q[:, i]) for i in range(3)], -1); ch = []; x = g.uniform(.1, gap) * u
    def strand(y, L, r, sd): y = float(np.clip(y, 0, s[-1])); q, o = at(y, P), unit(at(y, O)); v = np.linspace(0, 1, 14); X = q + o * u * (.040 + r / u * .0022 + .016 * noise1(v * 3, sd))[:, None] - UP * (L * v)[:, None] + np.cross(UP, o) * (u * .035 * noise1(v * 2.2, sd + 7) * v)[:, None]; b = g.uniform(.95, 1.30); ch.append((X, r * np.interp(v, [0, .10, .35, .75, .92, 1], [1.7, 1.25, .95, .70, .82 * b, .70 * b]) * (1 + .10 * noise1(v * 6, sd + 3)), None, None))
    while x < s[-1] - .2 * u:
        half = u * float(g.choice([.10, .16, .24, .34, .5, .75])) * g.uniform(.8, 1.2); x = min(max(x, half * 1.12), s[-1] - half * 1.12); L0 = drop * (g.uniform(.22, .7) if g.random() < .55 else g.uniform(.7, 1.10)); e = np.clip(np.linspace(x - half * 1.1, x + half * 1.1, max(7, int(half / u * 26))), 0, s[-1]); q, o = at(e, P), unit(at(e, O)); hump = np.sin(np.linspace(.12, math.pi - .12, len(e))) ** .6; ch.append((q - o * u * .16 + UP * u * .02, u * 17 * hump, u * 5.5 * hump, o)); ch.append((q + o * u * .02 - UP * u * (.03 + .05 * hump * (1 + noise1(e / u * 5, seed + 5)))[:, None], u * (5.4 + 2.2 * noise1(e / u * 6, seed + 9)) * hump + 1, None, None))
        for i in range(1 + int(half / u > .3) + int(half / u > .6)): y = x + half * g.uniform(-.65, .65); strand(y, L0 * g.uniform(.75, 1.0), u * g.uniform(6.0, 9.5), seed * 13 + i + int(x * 100))                                            # 主的
        y = x - half
        while y < x + half: f = (y - x) / half; strand(y, L0 * max(.10, (1 - .6 * f * f) * g.choice([.18, .3, .45, .7, .95], p=[.22, .26, .24, .18, .10]) * g.uniform(.8, 1.25)), u * float(np.clip(3.6 * math.exp(g.normal(0, .42)), 1.9, 8)), seed * 19 + int(y * 1000)); y += u * float(np.clip(.105 * math.exp(g.normal(0, .5)), .04, .30))
        x += half * 2 + u * gap * g.uniform(.10, 1.7)
    e = np.linspace(0, s[-1], int(s[-1] / (.10 * u)) + 2); w = 1 + .45 * noise1(e / (.35 * u), seed + 71); ch.append((at(e, P) - UP * u * .02, u * 3.6 * w, u * 5.2 * w, unit(at(e, O))))              # 一圈不断的唇边
    return ch


def bed(name, seed=0):
    """坛面上堆的碎蜡，和漫过坛沿挂下来的蜡。"""
    q = garden.BIG if name == '中' else garden.SML; big = name == '中'; u = 1.0 if big else .56; g = rng(seed + 21); c, r, h = q['c'], q['r'], q['h']; ch = []; P0, R0, _ = garden.bones(name)[0]; i = int(np.argmin(np.abs(P0[:, 2] - h))); t, tr = P0[i, :2], R0[i]
    def blob(o, b, L, rr, fl): x = np.linspace(-.97, .97, 7); w = np.sqrt(1 - x * x); ch.append((o + A(math.cos(b), math.sin(b), 0) * (x * (rr / 100 + L))[:, None], rr * w, rr * fl * w, A(-math.sin(b), math.cos(b), 0)))          # 一滴摊开的蜡：两头收圆的扁片
    for i in range(90 if big else 80):                                                                                      # 树脚下一滩，边上一舌一舌的
        a = g.uniform(0, math.tau); q = tr * (.95 + 1.10 * g.uniform(0, 1) ** 1.3); o = A(*(t + q * A(math.cos(a), math.sin(a)))); rr = u * g.uniform(18, 40); blob(A(*o, h + u * .13 * math.exp(-(q / tr - .95) * 1.6)), a + g.normal(0, .3), u * g.uniform(.05, .40), rr, g.uniform(.20, .34)) if np.hypot(*(o - c)) < r - .1 else None
    for i in range(120 if big else 100): a = g.uniform(0, math.tau); q = (r + .02) * g.uniform(0, 1) ** .5; rr = u * g.uniform(16, 44); blob(A(c[0] + q * math.cos(a), c[1] + q * math.sin(a), h - u * .02), g.uniform(0, math.tau), rr * g.uniform(.002, .012), rr, g.uniform(.14, .24))       # 铺底的一层，大片、扁
    for i in range(190 if big else 150): a = g.uniform(0, math.tau); q = (r + .06) * g.uniform(0, 1) ** .5; rr = u * min(15, 4 + 4 * g.exponential(1.0)); blob(A(c[0] + q * math.cos(a), c[1] + q * math.sin(a), h + u * .05), g.uniform(0, math.tau), 0, rr, g.uniform(.45, .8))                    # 刚滴上去的，圆鼓鼓
    for i in range(130 if big else 105):                                                                                    # 坛沿里侧堆起来的一圈，高高低低
        a = g.uniform(0, math.tau); q = r * (g.uniform(.90, 1.04) if big else g.uniform(.88, 1.06)); lift = max(0, noise1(np.array([a * 2.1]), seed + 5)[0]); blob(A(c[0] + q * math.cos(a), c[1] + q * math.sin(a), h + u * (.02 + .20 * lift * g.random())), a + math.pi / 2 + g.normal(0, .5), u * g.uniform(.05, .34), u * g.uniform(12, 26), g.uniform(.40, .70))
    e = np.linspace(0, math.tau, 60); ch += [((np.c_[c[0] + (r + .05) * np.cos(e), c[1] + (r + .05) * np.sin(e), 0 * e + h + .01]), u * 22, u * 5, np.c_[np.cos(e), np.sin(e), 0 * e])]
    out = M().put(only(mesh(ch, .030 if big else .015, 8.5 if big else 5.0), crumb=.45 * u)); s = h / 2.45; R = r + .39 * s; e = np.linspace(0, math.tau, 240 if big else 160); P = np.c_[c[0] + R * np.cos(e), c[1] + R * np.sin(e), 0 * e + h - .06 * s]; O = np.c_[np.cos(e), np.sin(e), 0 * e]
    for a, b in zip(range(0, len(P), 40), range(41, len(P) + 41, 40)): out.put(mesh(fringe(P[a:b], O[a:b], u, h * (.72 if big else .92), seed + a, 1.0 if big else .62), .022 if big else .011, 2.8 if big else 1.6))
    return out


def spill(name, seed=0):
    """坛脚下一圈：漫下来的蜡在这里一滩压着一滩，边上是圆头的舌头；大滩中间鼓起来，是上头一直往下滴垫高的。"""
    big = name == '中'; q = garden.BIG if big else garden.SML; u = 1.0 if big else .56; g = rng(seed + 31); out = M(); c, r = q['c'], q['r'] + .50 * q['h'] / 2.45; e = lambda a: A(math.cos(a), math.sin(a), 0); n = 19 if big else 17
    for j in range(n):
        a = math.tau * (j + g.uniform(-.35, .35)) / n; R = u * g.uniform(.45, 1.25); o = A(c[0], c[1], 0) + e(a) * (r + R * g.uniform(-.05, .28)); th = u * g.uniform(3.4, 6.0); ch = wax.pool(o, R, seed * 40 + j, int(g.integers(9, 15)), th, g.uniform(.72, 1.0), .004, True, int(g.integers(2, 4)))
        for i in range(g.integers(1, 5)): h = u * g.uniform(.10, .42); w = u * g.uniform(5, 11); t = np.linspace(0, 1, 7); p0 = o + e(g.uniform(0, math.tau)) * R * g.uniform(0, .42); ch.append((p0 + UP * (h * t)[:, None], w * np.interp(t, [0, .25, .7, 1], [2.0, 1.15, .8, .62]), None, None))                             # 滴出来的蜡笋
        out.put(mesh(ch, .024 if big else .013, 3.4 if big else 2.2))
    return out


# ---------- 近处 ----------
def cluster(seed=0):
    """右前角一丛点着的蜡烛，站在一大滩蜡上；身后是一堆高过人的蜡丘，只露半边。返回 (蜡, 芯, 火)。"""
    g = rng(seed + 41); ch = []; wk, fire = M(), []; Y = -7.45; d = Y + p.D; L = [(1262, 652, 10.5, 0), (1318, 650, 10.5, .25), (1240, 678, 9.5, -.15), (1212, 692, 7, -.05), (1181, 712, 6, .05), (1300, 716, 7.5, -.55), (1286, 672, 8, .6), (1201, 707, 6, .35), (1226, 706, 6, .45), (1335, 690, 8, -.35), (1214, 716, 5.5, -.35), (1276, 700, 6, -.4), (1250, 716, 5, -.5)]
    for i, (x, y, r, dy) in enumerate(L):
        q = p.world(x, y, Y + dy); rr = r * (d + dy) / p.F * 100; a, w = wax.candle((q[0], q[1]), rr, max(.06, q[2]), seed + i, base=1.7); ch += a; wk.put(w)
        if i in (0, 1, 2, 3, 4, 5, 7): fire.append(here(q[0], q[1], q[2] + .035, 0, .082 + .055 * rr / 9))
    for i, (x, y, R) in enumerate(((5.45, Y + .10, .95), (4.55, Y - .10, .70), (4.0, Y + .28, .50), (5.2, Y - .55, .62), (3.55, Y - .05, .34), (4.75, Y + .55, .60), (6.1, Y - .55, .70))): ch += wax.pool((x, y), R, seed + 60 + i, 11, 2.6, .80, .002 * i, True, 2)                                        # 脚下一滩压一滩
    return mesh(ch, .012, 1.8), wk, fire


def flame_mesh():
    """一朵烛焰，高一米，原点在根上：立体的，不是片。深浅系数从根到尖由 0 到 1，材质照它上色：根上发蓝，当中白亮，尖上暖。"""
    t = np.linspace(0, 1, 16); f = t ** .5 * (1 - t); m = k.lathe(np.c_[np.maximum(f / f.max() * .16, 1e-4), t], 10); m.C = [np.clip(m.arrays()[0][:, 2], 0, 1)]; return m


CANDLES = [(-8.85, 4.75, 6, 1.0, 2, 0), (-11.75, 5.6, 3, 1.1, 0, 0), (6.35, 6.0, 6, 1.0, 2, 0), (-5.6, 8.6, 5, 1.0, 1, 0), (-8.9, 23.2, 5, 1.8, 1, 0), (7.4, 23.4, 5, 1.8, 1, 0), (11.0, 32.0, 5, 1.9, 0, 0), (-13.6, 26.5, 6, 1.8, 1, 0), (13.2, 25.0, 5, 1.8, 0, 0),
           (10.55, 5.25, 5, .72, 2, 1.80), (7.15, 5.75, 3, .62, 1, 1.80), (8.35, 3.45, 4, .85, 1, 0)]                               # (x, y, 几支, 多大, 点着几支, 站在多高)


def small(seed=0):
    """细蜡烛群：左前蜡丘脚边、阶梯根上、花坛边和坛面上、台地脚下，三五支一伙。返回 (蜡, 芯, 火)。"""
    g = rng(seed + 51); out, wk, fire = M(), M(), []
    for x, y, n, s, lit, z in CANDLES:
        ch = []; up = k.move((0, 0, z)); w0 = M()
        for i in range(n): r = g.uniform(2.6, 5.2) * s; h = g.uniform(.16, .75) * s; q = A(x + g.normal(0, .26) * s, y + g.normal(0, .22) * s); a, w = wax.candle(q, r, h, seed + i + int(abs(x) * 10), base=2.0); ch += a; w0.put(w); fire.append(here(*q, z + h + .03 * s, 0, .105 * s)) if i < lit else None
        out.put(mesh(ch, .010 * s + .004, 1.6 * s), up); wk.put(w0, up)
    return out, wk, fire


JOBS = {**{'蜡丘_' + n: (lambda n=n, i=i: mound(n, i + 1)) for i, n in enumerate(MOUNDS)}, '枝蜡_中': lambda: (on_limbs('中', 1),), '枝蜡_右': lambda: (on_limbs('右', 2),), '花蜡_中': lambda: (on_flowers('中', 1),), '花蜡_右': lambda: (on_flowers('右', 2),), '蜡珠_中': lambda: (beads('中'),), '蜡珠_右': lambda: (beads('右'),),
        '坛蜡_中': lambda: (bed('中', 1),), '坛蜡_右': lambda: (bed('右', 2),), '坛脚蜡_中': lambda: (spill('中', 1),), '坛脚蜡_右': lambda: (spill('右', 2),), '干蜡_中': lambda: (on_trunk('中', 1),), '干蜡_右': lambda: (on_trunk('右', 2),), '近处蜡烛': cluster, '细蜡烛': small}


def job(n): return n, JOBS[n]()


def parts():
    import multiprocessing as mp, os
    os.environ['OMP_NUM_THREADS'] = '1'; P = {}; fire = []
    with mp.get_context('spawn').Pool(4) as pool:
        for n, r in pool.imap_unordered(job, sorted(JOBS, key=lambda n: -('中' in n) - ('枝' in n)), chunksize=1): P[n] = Part('蜡', [(m, x) for m, x in zip(r, ('蜡', '芯')) if m.V]); fire += r[2] if len(r) > 2 else []
    P['烛焰'] = Part('蜡', [(flame_mesh(), '火')], fire); return P
