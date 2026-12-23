"""两侧的碎布山：她几百年剪下来的绸子，从大拱的腿后面一直堆到后殿的墙根。左边那座近而陡，右边那座顺着墙斜着往里退。
底下是一张起伏的面，面上照坡度一块块摆碎布（库在 cloths.py）；高处的碎布挂在从殿顶垂下来的经线上，一层压一层，像一片雪里的树。"""
import math, numpy as np
import plan as p, kit as k, cloths, drape
from plan import A, Part
from kit import M, rng, ss, noise1, unit
from slope import EDGE, FOOT, GOWN, LEVEL, SPIRES, WALK, inside, height, surface, wallmask
from cloths import Lay, T44, TALL, STRIP, ROLL, COLORS


FAR = dict(res=5, step=.09)                     # 离镜头远的不用那么密
EYES = [(0, -p.D, p.HC, 1 / 420, .62, .56)] + [(x, -p.D / p.METRE, z + p.HC / p.METRE, 1 / 220, .60, .36) for x, z in ((-7.5, .3), (-4.5, .3), (-1.5, .3), (1.5, .3), (4.2, 1.0), (5.7, 1.9), (6.6, 2.9), (4.5, 3.6), (1.2, 3.7), (-2, 3.9), (-5, 4.1))] + [(-4.6, 18.5 - p.D / p.METRE, 13.0, 1 / 220, .60, .36)]      # 从哪些地方看得见布山：全景，和跟着人一路走的打斗镜头。背着这些镜头的面都不留


def lips(side, g, gap, low=False):
    """沿着每一道阶沿撒点，彼此隔开 gap(y) 米；low：不在沿上，散在阶壁半腰。返回 [(x, y, 朝哪边垂（弧度，0 是朝镜头）, 这道阶壁多高, 离山脚多远)]。"""
    X, Y, _ = surface(side, .16); P = np.c_[X.ravel(), Y.ravel()] + g.uniform(-.08, .08, (X.size, 2)); P = P[wallmask(P[:, 0], P[:, 1])]; t = inside(P, FOOT[side]); P = P[(t > .25) & (t < 7)]; q0 = rank(P[:, 0], P[:, 1], side)[0]; want = np.floor(q0 + .2) + .82 + (0 if not low else g.uniform(-.30, -.06, len(P))); e = .07
    grad = lambda P: np.stack([rank(P[:, 0] + e, P[:, 1], side)[0] - rank(P[:, 0] - e, P[:, 1], side)[0], rank(P[:, 0], P[:, 1] + e, side)[0] - rank(P[:, 0], P[:, 1] - e, side)[0]], 1) / (2 * e)
    for _ in range(5): d = grad(P); m = np.maximum((d ** 2).sum(1), .08); P = P + d * ((want - rank(P[:, 0], P[:, 1], side)[0]) / m)[:, None].clip(-.25, .25)
    d = grad(P); ok = (np.abs(rank(P[:, 0], P[:, 1], side)[0] - want) < .06) & wallmask(P[:, 0], P[:, 1]) & (np.hypot(*d.T) > .25); P, d, want = P[ok], unit(-d[ok]), want[ok]; out, Q, R = [], np.zeros((0, 2)), np.zeros(0); hi = height(P[:, 0] - .10 * d[:, 0], P[:, 1] - .10 * d[:, 1], side); lo = height(P[:, 0] + .34 * d[:, 0], P[:, 1] + .34 * d[:, 1], side); t = inside(P, FOOT[side])
    for i in g.permutation(len(P)):
        r = gap(P[i, 1])
        if hi[i] - lo[i] < .22 or (len(Q) and (np.hypot(*(Q - P[i]).T) < r).any()): continue
        Q = np.vstack([Q, P[i]]); out.append((*P[i], math.atan2(d[i, 0], -d[i, 1]), hi[i] - lo[i], hi[i], want[i], t[i]))
    return out


def hung(lay, side, seed):
    """阶壁上垂着的布：每道阶沿上钉着一片片撕过的布，长的一直拖到下一阶；阶壁半腰再补几层短的，一片压一片；沿口上搁一条攒起来的，把钉的地方盖住。"""
    g = rng(seed); far = lambda y: 1 + .040 * max(y - 5, 0); COL = lambda: str(g.choice(COLORS, p=(.60, .31, .09))); keep = lambda x, y, a, w: (side == '左' and x < -8.9 and y < 7.2 and math.sin(a) < -.2) or (side == '右' and x > 8.6 and y < 7.2 and math.sin(a) > .2)
    for n, (gap, pick, tall, out, low) in enumerate(((.26, ('帘1', '帘3', '帘4', '幕1', '幕2', '幕3', '高1', '高2'), (.80, 1.25), .02, False), (.27, ('尖1', '尖3', '尖5', '尖6', '帘1', '帘3', '幕2'), (.40, .80), .05, True), (.27, ('尖1', '尖3', '尖5', '帘2', '帘3', '高1', '高3'), (.55, 1.15), .07, False), (.36, ('尖2', '尖5', '条1', '条3', '帘5'), (.35, .95), .10, True))):
        for x, y, a, h, z, _, t in lips(side, g, lambda y: gap * far(y), low):
            if keep(x, y, a, 0): continue
            k_ = str(g.choice(pick)); H = min(max(h, .45) * g.uniform(*tall), 2.6); s = H / LONG[k_]; w = np.clip(s * g.uniform(.8, 1.3) * (1.5 if k_[0] in '高条' else 1.1), .20, .62) * far(y) ** .5; d = A(math.sin(a), -math.cos(a)) * (out - .05); lay.put(k_, T44((x + d[0], y + d[1], z + g.uniform(-.10, .05) - .04 * n), a + g.normal(0, .25), A(w, w * 1.1, s), g.normal(-.03, .05)), COL())
    for x, y, a, h, z, _, t in lips(side, g, lambda y: .42 * far(y)):
        if g.random() < .72 and not keep(x, y, a, 0): s = g.uniform(.30, .50) * far(y) ** .7; lay.put(str(g.choice(ROLL)), T44((x + .02 * math.sin(a), y - .02 * math.cos(a), z - .07), a + g.normal(0, .16), A(s * g.uniform(.8, 1.3), s, s * g.uniform(.8, 1.1)), g.normal(0, .15)), COL())


LONG = {'尖1': 1.75, '尖2': 1.5, '尖3': 2.05, '尖4': 1.35, '尖5': 1.85, '尖6': 1.6, '高1': 3.5, '高2': 3.2, '高3': 3.8, '高4': 2.9, '帘1': 1.35, '帘2': 1.15, '帘3': 1.6, '帘4': 1.45, '帘5': .95, '幕1': 2.3, '幕2': 2.7, '幕3': 1.9, '条1': 2.6, '条2': 3.0, '条3': 2.1}      # 库里每块多长


def spots(P, r, g):
    """从 P 里挑点，彼此隔开 r（每点一个数）。返回挑中的编号。"""
    Q, R, out = np.zeros((0, P.shape[1])), np.zeros(0), []
    for i in g.permutation(len(P)):
        if len(Q) and (((Q - P[i]) ** 2).sum(1) < np.minimum(r[i], R) ** 2).any(): continue
        Q = np.vstack([Q, P[i]]); R = np.r_[R, r[i]]; out.append(i)
    return out


def tent(x, y, H, z, a, g, big, res, m=None, slim=1.0, drag=1.0, top=None, tip=.2):
    """一顶：H 高的尖，m 片布绕着它垂下来，落到坡上再淌一截。a：坡朝哪边；top：尖顶定死在多高；tip：尖上那根细梢多长。返回要盖的布 [(做法, 参数)]。"""
    m = m or (3 if H < .6 * z else 4); out = []
    for j in range(m): q = (j - (m - 1) / 2) / m * 3.3 + g.normal(0, .12); w = H * g.uniform(.42, .74) * slim + .13 * z; f = g.uniform(.90, 1.0) if j else 1.0; out.append((drape.fan, dict(x=x, y=y, L=g.uniform(.45, 1.5) * z * big * 2 * drag, seed=int(g.integers(1 << 20)), W=(.012 * z, w), n=int(np.clip(round(w / z / (g.uniform(.065, .13) * min(1, big / .30))), 6 if H > 1.1 * z else 3, 9 if big > .3 else 11)), head=a * .55 + q, turn=1.6 / big, sway=.25, cap=.10 * z, zig=g.uniform(.24, .46), hem=float(g.random() < .45), drop=(H * f, .006 * z, H * slim * g.uniform(.12, .24)), top=None if top is None else top - (1 - f) * H, tip=0 if j else tip * z, fine=big, loose=1., **res)))
    return out


def drapes(side, seed, big=1.0):
    """满坡的碎布，低的先摆、高的压在上头。垫底的是顺坡往下淌的大片，陡的地方就是直直挂下来的长条；上头全是被线拎住一点吊起来的尖：褶子从尖上垂下来，到坡上摊开，再往下淌一截。近处小而密，远处大而疏。
    “前”是右边那座伸到人脚下的一截：道上只铺平的布，不立尖；道前头那面陡坡上的尖都矮，不高过道面；沿口搭一排短的。返回 (网格, 颜色)，和盖好以后的地形。"""
    near = side == '前'; m_ = big / .42; size = .46 if near else big; g = rng(seed); X, Y, Z = surface(side, .06 * m_); G = drape.Ground((X.min() - 1, Y.min() - 1), (X.max() + 1, Y.max() + 1), lambda x, y: height(x, y, side), .045 * m_); gx, gy = np.gradient(Z, .06 * m_); P = np.c_[X.ravel(), Y.ravel(), Z.ravel() * .75, np.hypot(gx, gy).ravel()]; t = np.clip(inside(P[:, :2], FOOT[side]), 0, 9); ok = (Z.ravel() > .06) & wallmask(P[:, 0], P[:, 1])
    if side == '右': ok &= P[:, 1] > 2.7
    if near: ok &= (P[:, 1] < 3.1) & (P[:, 0] < 9.2)
    P, t = P[ok], t[ok]; rk = np.interp(P[:, 2] / .75, LEVEL, np.arange(len(LEVEL))); L = {}; far = np.full(len(P), 1.) if near else 1 + .045 * np.maximum(P[:, 1] - 5, 0); res = lambda y: FAR if y > 12 else dict(res=7, step=.032 * m_); front = near & (P[:, 1] < EDGE); walk = near & (P[:, 1] < .62) & ~front; last = 50
    def slope_at(x, y): d = G.down(x, y, .4 * m_); return math.atan2(d[0], -d[1]) if np.hypot(*d) > .05 else g.uniform(-.6, .6)
    for i in spots(P[:, :3], (.27 if near else .38) * far * (1 + .04 * t) * np.where(walk, .85, 1), g):
        x, y, _, steep = P[i]; z = size * far[i]; s = ss(.7, 2.0, steep); w = g.uniform(.8, 1.7) * z * (1 - .35 * s) * (.6 if walk[i] else 1); u = g.uniform(.3, .5) * (1 - s) + g.uniform(.6, .95) * s; L.setdefault((last if front[i] else int(rk[i] / .5), rk[i] if front[i] else 0), []).append((drape.fan, dict(x=x, y=y, L=g.uniform(1.4, 3.2) * z * (1 + .9 * s) * (.8 if walk[i] else 1), seed=int(g.integers(1 << 20)), W=(w * u, w), n=int(np.clip(round(w / big / g.uniform(.12, .24)), 3, 15)) if near else int(np.clip(round(w / z / g.uniform(.09, .16)), 3, 12)), head=slope_at(x, y) + g.normal(0, .5) * (1 - .5 * s), turn=g.uniform(.7, 1.8) / big, sway=g.uniform(.3, .8) * (1 - .5 * s), cap=(.03 if walk[i] else .055 if near else .12 * z), zig=.26 + .24 * s, hem=float(g.random() > .75 * s), fine=big, loose=1., **res(y))))
    for i in spots(P[:, :3], np.where(front, .62, .40 if near else .50) * far * g.uniform(.75, 1.35, len(P)), g):
        if walk[i]: continue
        x, y = P[i, :2]; z = far[i] ** .8 * (.8 if near else 1); H = (.30 + .75 * g.random() ** 1.6) * z * (1 + .10 * rk[i]); top = None
        if front[i]: top = min(P[i, 2] / .75 + H, float(height(x, EDGE + .1, side)) - .02); H = top - P[i, 2] / .75
        if H > .24 * m_: L.setdefault((last, 1.5 + rk[i]) if front[i] else (int(rk[i] / .5), 1), []).extend(tent(x, y, H, z, slope_at(x, y), g, big, res(y), slim=1 - .35 * ss(.8, 2.2, P[i, 3]), top=top, tip=.06 if front[i] else g.uniform(.10, .34)))
    for x, y, top, w in SPIRES.get(side, []):
        z = (1 + .045 * max(y - 5, 0)) ** .8; h0 = float(height(x, y, side)); r = int(np.interp(h0, LEVEL, np.arange(len(LEVEL))) / .5); H = max(top - h0, .7); S = L.setdefault((r, 2), []); S.extend(tent(x, y, H, z, slope_at(x, y), g, big, res(y), 4, np.clip(1.25 * w / H ** .75, .30, 1), 1.3, top, .3))
        for j in range(3): b = g.uniform(-1.9, 1.9); q = g.uniform(.35, .75) * w; h = H * g.uniform(.38, .78); u, v = x + q * math.sin(b), y - q * math.cos(b); S.extend(tent(u, v, h, z, slope_at(u, v), g, big, res(y), 3, np.clip(1.1 * w / h ** .75, .35, 1), top=h0 + h, tip=.22))      # 旁边挤着几顶矮的
    x = 2.75
    while near and x < 7.35:                                                                                               # 走道沿口搭下来的一排
        z1 = float(height(x, EDGE + .1, side)); w = g.uniform(.16, .42); x += g.uniform(.07, .17)
        if z1 > .2: H = min(z1, .16 + .75 * g.random() ** 1.7); q = g.uniform(.10, .35); b = .04 + g.uniform(0, .06); L.setdefault((last + 1, int(g.integers(3))), []).append((drape.hang, dict(P=[(x, EDGE + q, z1 + .05), (x, EDGE + .04, z1 + .06), (x, EDGE - .05 - b, z1 - .03), (x, EDGE - .09 - b - .12 * H, z1 - .4 * H), (x, EDGE - .11 - b - .24 * H, z1 - .8 * H), (x, EDGE - .15 - b - .30 * H, z1 - H)], across=(1, 0, 0), W=[(0, w * .6), (.3, w * .8), (1, w * g.uniform(.7, 1.1))], seed=int(g.integers(1 << 20)), n=int(np.clip(round(w / g.uniform(.03, .06)), 3, 9)), zig=g.uniform(.3, .65), tips=(1, 4), amp=.60, cap=.05, res=6, step=.026)))
    out = drape.build(G, [L[i] for i in sorted(L)], EYES, 24); return [(m, c) for m, c in zip(out, map(str, g.choice(COLORS, len(out), p=(.60, .33, .07)))) if m], G


def _side(*a):
    """给进程池用。前头那截再量一下铺完布以后道有多高，查挡人、摆主角、以后做碰撞都用它。"""
    R, G = drapes(*a)
    if a[0] != '前': return R
    x = np.arange(1.9, 7.5, .05); Z = np.stack([G.at(x, 0 * x + y, False) for y in np.linspace(-.12, .12, 7)]); np.save(f'{k.WORK}/walk.npy', np.stack([x, np.median(Z, 0)], 1)); return R


def merged(name, R):
    """同一种颜色的并成一件。"""
    out = {}
    for m, c in R: out.setdefault(c, M()).put(m)
    return {f'{name}_{c}': Part('碎布', [(m, c)]) for c, m in out.items()}


def spire(lay, x, y, top, wide, side, seed, kids=2, z0=None):
    """一根经线拎起来的布：一整块从尖上直垂下来，三四米长的褶子一直拖进山里；外头错落挂几块短的，旁边再挤着一两个矮些的尖。"""
    g = rng(seed); z0 = float(height(A(x), A(y), side)[0]) if z0 is None else z0; L = max(top - z0, .8); n = str(g.choice(TALL, p=(.3, .2, .4, .1))); h = {'高1': 3.5, '高2': 3.2, '高3': 3.8, '高4': 2.9}[n]; D = np.clip(L + .5, 1.5, 4.4); w = wide * g.uniform(.75, .98)
    lay.put(n, T44((x, y, top), g.normal(0, .5), A(w * (.60 + .13 * D), w * (.60 + .13 * D), D / h), g.normal(-.02, .02))); lay.put(g.choice(STRIP), T44((x + g.normal(0, .05), y - .05, top + .10), g.uniform(-1, 1), A(1.3 * wide, 1.2 * wide, .40 * D / 2.6)))
    for f in (.12, .26, .42, .60):
        if L * (1 - f) < .5 or g.random() < .15: continue
        b = g.uniform(-1.4, 1.4); r = .02 + .12 * f * D * w; s = wide * g.uniform(.60, .95) * (.75 + .5 * f); lay.put(g.choice(['尖1', '尖3', '尖5', '条3', '帘3'] if f < .5 else ['尖2', '尖5', '尖6', '帘1', '帘3']), T44((x + r * math.sin(b), y - r * math.cos(b), top - f * D), b, s * A(.80, .80, 1.2), g.normal(-.10, .04)))
    for i in range(kids):
        if g.random() < .8: b = g.uniform(-1.9, 1.9); q = g.uniform(.32, .62) * wide; spire(lay, x + q * math.sin(b), y - q * math.cos(b) * .8, top - g.uniform(.35, 1.0) * min(L * .35, 1.3), wide * g.uniform(.55, .8), side, seed * 7 + i, 0, z0)


def dais(seed=75):
    """雕像脚下：两层石台裹在碎布里。台沿上挂着一圈撕过的布条，直直垂到下一层；台面上揉着一团团；裙摆化进最上头那堆里。"""
    g = rng(seed); X, Y, _ = surface('座', .1); G = drape.Ground((X.min() - 1.2, Y.min() - 1.2), (X.max() + 1.2, Y.max() + 1.2), lambda x, y: np.maximum(height(x, y, '座'), np.interp(np.hypot(x - p.S[0], (y - p.S[1]) / .98), *GOWN.T))); C = p.SEAT
    def ring(n, r0, r1, L0, L1, w0, w1, free, top, c=C, wide=2.6, **kw):
        """绕着台子一圈往外淌的布：从离中轴 r0 到 r1 的地方起头；top：起头那边是下头的几成宽。分两拨，压着摆。"""
        S = []
        for i in range(n): a = (i + .5 + g.normal(0, .30)) / n * 2 * wide - wide; r = g.uniform(r0, r1); w = g.uniform(w0, w1); S.append((drape.fan, dict(x=c[0] + r * math.sin(a), y=c[1] - r * math.cos(a) * .98, L=g.uniform(L0, L1), seed=int(g.integers(1 << 20)), W=(w * g.uniform(*top), w), n=int(np.clip(round(w / g.uniform(.07, .13)), 3, 8)), head=a + g.normal(0, .16), turn=2.2, hem=float(g.random() > free), fine=.6, loose=1., **(dict(step=.055, res=7, sway=.25, cap=.09, zig=g.uniform(.25, .5)) | kw))))
        return [S[::2], S[1::2]]
    def crumple(n, r0, r1, c=C): return [[(drape.fan, dict(x=c[0] + r * math.sin(a), y=c[1] - r * math.cos(a), L=g.uniform(.35, .85), seed=int(g.integers(1 << 20)), W=(.10, g.uniform(.35, .75)), n=int(g.integers(3, 6)), head=a + g.normal(0, 1.1), turn=.6, sway=1.2, amp=.95, cap=.13, zig=.4, hem=float(g.random() < .5), fine=.5, loose=1., step=.05, res=7)) for _ in range(n) for a, r in [(g.uniform(-2.3, 2.3), g.uniform(r0, r1))]]]
    def rim(n, R, z1, z0, w0, w1, lo, hi, out):
        """台沿上垂下来的一圈：从台面里头搭过沿，直直挂到下一层，底下撕成长短不齐的尖。"""
        S = []
        for i in range(n): a = (i + .5 + g.normal(0, .35)) / n * 5.4 - 2.7; w = g.uniform(w0, w1); H = (z1 - z0) * g.uniform(lo, hi); o = out + g.uniform(0, .05); q = g.uniform(.25, .7); P = [(R - q, z1 + .10), (R - .10, z1 + .10 + o * .5), (R + .05 + o, z1 - .04), (R + .10 + o, z1 - .40 * H), (R + .13 + o, z1 - .75 * H), (R + .20 + o, z1 - H)]; S.append((drape.hang, dict(P=[(C[0] + r * math.sin(a), C[1] - r * math.cos(a) * .98, z) for r, z in P], across=(math.cos(a), math.sin(a), 0), W=[(0, w * .6), (.35, w * .85), (1, w * g.uniform(.8, 1.15))], seed=int(g.integers(1 << 20)), n=int(np.clip(round(w / g.uniform(.055, .10)), 4, 12)), zig=g.uniform(.25, .55), tips=(2, 5), amp=.60, cap=.08, res=8, step=.045)))
        return [S[::2], S[1::2]]
    L = rim(50, 4.80, 1.24, .41, .5, 1.0, 1.2, 1.6, .0) + rim(46, 4.80, 1.26, .41, .25, .7, .5, 1.3, .05) + crumple(60, 4.1, 4.85) + rim(42, 3.86, 1.95, 1.30, .5, 1.0, 1.2, 1.6, .0) + rim(38, 3.86, 1.97, 1.30, .25, .7, .5, 1.3, .05) + crumple(60, 3.0, 3.9) + ring(44, 2.2, 3.0, .8, 1.9, .3, .8, .8, (.06, .3), p.S, zig=.5) + ring(30, 1.35, 2.0, 1.4, 2.6, .4, .9, .6, (.03, .15), p.S, zig=.5) + crumple(40, 2.2, 3.2, p.S) + ring(26, 1.0, 1.4, 1.5, 3.0, .4, .8, .4, (.03, .10), p.S, zig=.5) + crumple(36, 5.0, 5.5)
    for _ in range(7): a, r = g.uniform(-1.5, 1.5), g.uniform(3.2, 4.4); L.append(tent(C[0] + r * math.sin(a), C[1] - r * math.cos(a), g.uniform(.25, .5), .9, a, g, .55, dict(step=.05, res=7), 3))
    R = drape.build(G, L, EYES, 24); return [(m, c) for m, c in zip(R, map(str, g.choice(COLORS, len(R), p=(.82, .16, .02)))) if m]


def ground(side):
    """布山的底：顺着坡一道道的褶，从碎布缝里露出来也还是布。"""
    X, Y, Z = surface(side, dict(座=.13, 前=.06).get(side, .11)); gx, gy = np.gradient(Z, X[1, 0] - X[0, 0]); a = np.arctan2(gy, gx); t = X * np.sin(a) - Y * np.cos(a); q = 2.4 if side == '前' else 1.; w = noise1(t * 4.6 * q + .6 * noise1(Z * 1.3, 51), 52) + .5 * noise1(t * 11 * q + noise1(Z * 2, 53), 54); steep = ss(.3, 1.2, np.hypot(gx, gy)); d = .35 if side == '前' else 1.; m = k.grid(np.stack([X, Y, Z - d * (.15 - .13 * w * steep)], -1), (.36 + .18 * w).ravel() * (1 if d == 1 else 1.7)); V, Q, _, C = m.arrays(); base = p.STEP_H if side == '座' else 0; ok = (Z.ravel() > base - .30) & wallmask(V[:, 0], V[:, 1]); return M().add(V, Q[ok[Q].any(1)], C)


def parts():
    P = {}
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as q: R = {a[0]: q.apply_async(_side, a) for a in (('左', 71, .42), ('右', 73, .42), ('前', 79, .25))}; seat = q.apply_async(dais); R = {n: x.get() for n, x in R.items()}; R['座'] = seat.get()
    for side, r in R.items(): P['山布_底_' + side] = Part('碎布', [(ground(side), '灰绸')]); P.update(merged('山布_' + side, r))
    return P


if __name__ == '__main__':
    import sys, time; t = time.time(); Q = parts(); print(sum(len(q.at or [0]) for q in Q.values()), '块', sum((2 * sum(map(len, m.Q)) + sum(map(len, m.T))) * len(q.at or [0]) for q in Q.values() for m, _ in q.meshes), '三角面', round(time.time() - t, 1), 's')
