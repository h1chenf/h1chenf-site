"""两侧的碎布山：她几百年剪下来的绸子，从大拱的腿后面一直堆到后殿的墙根。左边那座近而陡，右边那座顺着墙斜着往里退。
底下是一张起伏的面，面上照坡度一块块摆碎布（库在 cloths.py）；高处的碎布挂在从殿顶垂下来的经线上，一层压一层，像一片雪里的树。"""
import math, functools, numpy as np
import plan as p, kit as k, cloths
from plan import A, Part
from kit import M, rng, ss, noise1, unit
# 山脚线（从左往右绕着山走，山在它的里侧）；(离山脚多远, 占最高的几成)；每处最高多少
LEFT = A((-18, 2.3), (-11.2, 2.5), (-9.7, 3.1), (-8.7, 3.7), (-7.6, 3.9), (-6.5, 4.4), (-5.9, 5.6), (-5.95, 7.3), (-6.6, 9.6), (-7.6, 12.4), (-9.4, 15.5), (-12.5, 18.0), (-18, 19))
RIGHT = A((6.6, 31.0), (4.2, 27.5), (2.35, 23.4), (1.55, 19.6), (2.1, 16.6), (3.5, 13.3), (5.0, 10.4), (6.5, 7.5), (7.7, 5.2), (8.6, 4.0), (9.7, 3.1), (11.2, 2.5), (18, 2.3))
RISE = A((-1, -.35), (0, 0), (.4, .08), (.9, .19), (1.5, .34), (2.2, .52), (3.0, .72), (3.9, .89), (5.0, 1.0), (30, 1.0))
SEAT = A(*[(p.S[0] + 5.05 * math.cos(a), p.S[1] + 5.05 * math.sin(a) * .98) for a in np.linspace(math.pi, 3 * math.pi, 49)])      # 雕像脚下布台的边
DAIS = A((-1, 0), (0, .02), (.12, .50), (.28, .80), (.95, .94), (1.10, 1.28), (1.24, 1.52), (1.75, 1.66), (2.3, 1.90), (3.2, 2.15), (9, 2.4))     # 布台：离边多远, 比踏步顶高多少；两层
TOP = dict(左=lambda x, y: 7.4 - .30 * np.maximum(y - 9, 0), 右=lambda x, y: np.interp(y, [4, 7, 11, 15, 20, 25, 31], [5.6, 7.0, 6.3, 5.0, 4.2, 3.6, 3.2]))
FOOT = dict(左=LEFT, 右=RIGHT, 座=SEAT)


def inside(P, C, step=.1):
    """每个点离山脚线多远，山里头是正的。"""
    C = k.curve(np.c_[C, 0 * C[:, 0]], 260)[:, :2] if len(C) < 40 else C; a, b = C[:-1], C[1:]; d = b - a; P = np.asarray(P, float).reshape(-1, 2); best = np.full(len(P), 1e9); sg = np.ones(len(P))
    for i in range(len(a)):
        t = np.clip(((P - a[i]) @ d[i]) / (d[i] @ d[i]), 0, 1); q = P - a[i] - t[:, None] * d[i]; r = np.hypot(*q.T); m = r < best; best[m] = r[m]; sg[m] = np.sign(d[i][0] * q[m, 1] - d[i][1] * q[m, 0])
    return best * sg


def height(x, y, side):
    """布山的面：山坡一阶一阶的，阶上堆着、阶下垂着。"""
    x, y = np.asarray(x, float), np.asarray(y, float); sh = x.shape; x, y = x.ravel(), y.ravel()
    if side == '座': t = inside(np.c_[x, y], SEAT); a = np.arctan2(x - p.S[0], y - p.S[1]); t = t + .16 * noise1(a * 3.1, 41) + .07 * noise1(a * 9.7, 42); return (p.STEP_H + np.interp(t, *DAIS.T) + .10 * ss(.2, .6, t) * noise1(x * 1.9, 43) * noise1(y * 2.3, 44)).reshape(sh)
    s = 1 if side == '左' else -1; t = inside(np.c_[x, y], FOOT[side]); s0 = 11 if side == '左' else 23
    t = t + .32 * noise1(x * .8 + y * .5, s0) + .22 * noise1(y * 1.3 - x * .4, s0 + 1); h = np.interp(t, *RISE.T) * TOP[side](x, y); w = noise1(x * .45 - y * .35, s0 + 2) + .4 * noise1(x * 1.1 + y * .8, s0 + 7); q = h / 1.9 + .45 * w; step = (np.floor(q) + ss(.36, .86, q - np.floor(q)) - .45 * w) * 1.9; h = np.where(h > .5, h + (step - h) * (.50 + .28 * noise1(x * .7 - y * .5, s0 + 9)) * ss(.5, 1.5, h), h)
    h = h + ss(.2, 1.5, h) * (.22 * noise1(x * 1.7 + 3, s0 + 3) * noise1(y * 1.9, s0 + 4) + .14 * noise1(x * 2.9 + y * 2.1, s0 + 5)); fl = np.where(y > p.STEP_Y + .4, p.STEP_H, 0); return np.maximum(h, fl * 0 - .4).reshape(sh)


def surface(side, step=.22):
    C = FOOT[side]; lo, hi = C.min(0) - .4, C.max(0) + .4; hi = np.maximum(hi, 0) if False else hi
    if side == '左': lo[0] = -14.4
    if side == '右': hi[0] = 12.4
    if side != '座': lo[1] = max(lo[1], 3.4)
    else: lo[0], hi[0] = C.min(0)[0] - .1, C.max(0)[0] + .1
    x, y = np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step); X, Y = np.meshgrid(x, y, indexing='ij'); Z = height(X, Y, side); return X, Y, Z


def wallmask(x, y):
    """后殿的墙外头、大拱的腿里头不摆。"""
    C = p.columns(); from matplotlib.path import Path; ok = Path(np.vstack([[C[0][0], -5], C, [C[-1][0], -5]])).contains_points(np.c_[x, y], radius=-.1); leg = (np.abs(x) > 9.05) & (y < 6.55); return ok & ~leg


def T44(o, rz, s, tilt=0.0):
    """摆一块：先放大，再绕横轴歪 tilt（负的是下头往外翘），再转到朝 rz。"""
    c, q = math.cos(rz), math.sin(rz); R = np.array([[c, -q, 0], [q, c, 0], [0, 0, 1.]]); a, b = math.cos(tilt), math.sin(tilt); m = np.eye(4); m[:3, :3] = R @ np.array([[1, 0, 0], [0, a, -b], [0, b, a]]) @ np.diag(np.broadcast_to(s, 3)); m[:3, 3] = o; return m


TALL, WIDE = ['高1', '高2', '高3', '高4'], ['幕1', '幕2', '幕3']
TENT, CURTAIN, ROLL, PILE, STRIP = (['尖1', '尖2', '尖3', '尖4', '尖5', '尖6'], ['帘1', '帘2', '帘3', '帘4', '帘5'], ['卷1', '卷2', '卷3', '卷4'], ['堆1', '堆2', '堆3', '堆4'], ['条1', '条2', '条3'])
COLORS = ('白绸', '灰绸', '蓝灰绸')
class Lay:
    """往下摆：记着哪块碎布、什么颜色、摆在哪。"""
    def __init__(s, seed): s.at = {}; s.g = rng(seed)
    def put(s, n, T, col=None): col = col or s.g.choice(COLORS, p=(.66, .27, .07)); s.at.setdefault((n, col), []).append(T)
    def parts(s, name, group='碎布'): B = cloths.library(); return {f'{name}_{n}_{c}': Part(group, [(B[n], c)], at) for (n, c), at in s.at.items()}


def cover(lay, side, dmin, seed, size=1.0, far=.030, keepout=None):
    """在山坡上撒点，挨着摆。陡的地方挂，缓的地方堆，近处小而密，远处大而疏。size：布块放大几倍。"""
    g = rng(seed); X, Y, Z = surface(side, .1); gx, gy = np.gradient(Z, .1); n = 160000; ix = g.integers(0, X.shape[0], n), g.integers(0, X.shape[1], n); w = np.sqrt(1 + gx ** 2 + gy ** 2); base = p.STEP_H if side == '座' else 0; keep = (g.random(n) * 3.4 < np.minimum(w[ix], 3.4)) & (Z[ix] > base + .02); x, y, z, sx, sy = (q[ix][keep] for q in (X, Y, Z, gx, gy)); ok = wallmask(x, y) & (keepout(x, y) if keepout else True); x, y, z, sx, sy = (q[ok] for q in (x, y, z, sx, sy)); sz = 1 + far * np.maximum(y - 5, 0) * (side != '座')
    cell = {}; m = []; q = np.c_[x, y, z * .8] / sz[:, None]; c = np.floor(q / dmin).astype(int); near = [(a, b, d) for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1)]
    for i, (a, b, d) in enumerate(c.tolist()):
        if any(((q[i] - q[j]) ** 2).sum() < dmin * dmin for e in near for j in cell.get((a + e[0], b + e[1], d + e[2]), ())): continue
        cell.setdefault((a, b, d), []).append(i); m.append(i)
    x, y, z, sx, sy, sz = (q[m] for q in (x, y, z, sx, sy, sz)); sl = np.arctan(np.hypot(sx, sy)); u = -np.stack([sx, sy], 1) / np.maximum(np.hypot(sx, sy), 1e-6)[:, None]; long = 1.15 * size * sz
    for _ in range(2): D = long * np.cos(sl) + .04; q = [height(x + u[:, 0] * D * f, y + u[:, 1] * D * f, side) for f in (.35, .7, 1.0)]; sl = np.arctan2(np.maximum(z - q[2], 0), D)
    lift = np.clip(np.maximum(q[0] - (z - .35 * np.tan(sl) * D), q[1] - (z - .7 * np.tan(sl) * D)), 0, .5) * np.cos(sl)                      # 坡面鼓出来多少，布就抬多高
    for i in range(len(x)):
        a = math.degrees(sl[i]); down = math.atan2(u[i, 0], -u[i, 1]) if a > 8 else 0.; rz = .85 * down + g.normal(0, .14); s = size * sz[i] * g.uniform(.80, 1.2); n = A(u[i, 0] * math.sin(sl[i]), u[i, 1] * math.sin(sl[i]), math.cos(sl[i])); o = A(x[i], y[i], z[i]) + n * (.8 * lift[i] - .03 + g.uniform(0, .06)); c = g.random(); lean = -math.radians(np.clip(86 - a, 4, 52))      # 顺着坡躺下来：上头埋进坡里、下头翘出来，一片压着一片，像瓦
        if z[i] < base + .22: lay.put(g.choice(PILE), T44(o - [0, 0, .14], g.uniform(0, 6.3), s * g.uniform(.6, .9)))
        elif a > 30 and c < .42: q = s * g.uniform(.62, .82); lay.put(g.choice(WIDE), T44(o, rz, q * A(1.05, 1.1, 1), lean))                                   # 坡上：大片的帘
        elif a > 30 and c < .68 or a > 66: lay.put(g.choice(CURTAIN), T44(o, rz, s * A(1, 1.1, 1.05), lean))
        elif a > 30: q = s * g.uniform(.85, 1.25); lay.put(g.choice(TENT), T44(o + [0, 0, .36 * q], rz + g.normal(0, .3), q * A(1.15, 1.15, 1), lean * .6))              # 尖，尖头露在外面
        elif c < .35: lay.put(g.choice(ROLL), T44(o - [0, 0, .08], rz + g.normal(0, .3), s * g.uniform(.5, .8))); lay.put(g.choice(CURTAIN), T44(o - n * .02 + A(u[i, 0], u[i, 1], 0) * .14 * s, rz, s * A(.95, 1, .85), math.radians(-6)))      # 阶沿：卷，前半截垂下去
        else: lay.put(g.choice(PILE), T44(o - [0, 0, .08], g.uniform(0, 6.3), s))
    return len(m)


# 从殿顶垂下来的经线上挂着的碎布：(x, y, 顶多高, 底下最宽几倍)。顶高是从图上一根根量的
SPIRES = dict(左=[(-9.55, 6.7, 8.9, 1.05), (-9.95, 7.6, 9.7, 1.0), (-9.05, 7.5, 8.1, .95), (-8.55, 7.1, 6.9, .85), (-10.6, 9.4, 10.2, 1.1), (-9.3, 9.2, 8.6, .95), (-8.3, 8.6, 6.8, .85), (-7.6, 9.2, 5.7, .8), (-8.6, 10.8, 7.4, .9), (-7.2, 10.6, 4.9, .75), (-10.4, 12.0, 8.8, 1.0), (-8.0, 12.4, 5.9, .8), (-9.5, 14.2, 6.6, .9), (-9.1, 5.9, 6.2, .8), (-8.4, 5.9, 5.0, .7), (-7.9, 6.6, 5.6, .75), (-7.4, 7.4, 4.6, .7), (-7.0, 8.6, 4.2, .65), (-6.9, 6.3, 3.4, .6)],
    右=[(9.75, 6.9, 8.7, 1.1), (9.1, 7.7, 8.9, 1.0), (10.3, 8.4, 9.4, 1.1), (8.5, 8.8, 7.8, .95), (9.5, 10.0, 8.8, 1.0), (7.7, 10.2, 6.7, .9), (8.6, 11.6, 8.1, 1.0), (7.0, 12.0, 6.5, .9), (9.7, 13.2, 8.6, 1.05), (7.9, 13.8, 7.6, 1.0), (6.2, 13.9, 5.9, .85), (8.9, 15.6, 7.7, 1.0), (7.0, 15.8, 7.0, .95), (5.3, 15.9, 5.5, .85), (8.0, 17.8, 7.0, 1.0), (6.1, 17.9, 6.6, .95), (4.4, 18.1, 5.0, .85), (7.3, 20.2, 6.6, 1.0), (5.3, 20.3, 6.0, .95), (3.6, 20.6, 4.7, .85), (6.4, 22.7, 6.0, 1.0), (4.6, 23.0, 5.5, .95), (7.2, 24.6, 5.8, 1.0), (5.6, 25.8, 5.2, .95)])


def spire(lay, x, y, top, wide, side, seed, kids=2):
    """一根经线拎起来的布：一整块从尖上直垂下来，三四米长的褶子一直拖进山里；外头错落挂几块短的，旁边再挤着一两个矮些的尖。"""
    g = rng(seed); z0 = float(height(A(x), A(y), side)[0]); L = max(top - z0, .8); n = str(g.choice(TALL, p=(.3, .2, .4, .1))); h = {'高1': 3.5, '高2': 3.2, '高3': 3.8, '高4': 2.9}[n]; D = np.clip(L + .5, 1.5, 4.4); w = wide * g.uniform(.75, .98)
    lay.put(n, T44((x, y, top), g.normal(0, .5), A(w * (.60 + .13 * D), w * (.60 + .13 * D), D / h), g.normal(-.02, .02))); lay.put(g.choice(STRIP), T44((x + g.normal(0, .05), y - .05, top + .10), g.uniform(-1, 1), A(1.3 * wide, 1.2 * wide, .40 * D / 2.6)))
    for f in (.12, .26, .42, .60):
        if L * (1 - f) < .5 or g.random() < .15: continue
        b = g.uniform(-1.4, 1.4); r = .02 + .12 * f * D * w; s = wide * g.uniform(.60, .95) * (.75 + .5 * f); lay.put(g.choice(['尖1', '尖3', '尖5', '条3', '帘3'] if f < .5 else ['尖2', '尖5', '尖6', '帘1', '帘3']), T44((x + r * math.sin(b), y - r * math.cos(b), top - f * D), b, s * A(.80, .80, 1.2), g.normal(-.10, .04)))
    for i in range(kids):
        if g.random() < .8: b = g.uniform(-1.9, 1.9); q = g.uniform(.32, .62) * wide; spire(lay, x + q * math.sin(b), y - q * math.cos(b) * .8, top - g.uniform(.35, 1.0) * min(L * .35, 1.3), wide * g.uniform(.55, .8), side, seed * 7 + i, 0)


def spike(lay, x, y, top, r, seed, col='白绸'):
    """靠着柱脚挂下来、拖在地上的一撮：从钉子上垂下一长条，外头搭着几块，脚下堆开。"""
    g = rng(seed); q = r / .62; s = top / 1.55; lay.put('拖1', T44((x, y, top), g.uniform(-.6, .6), A(.62 * q * 1.25, .62 * q * 1.25, s)), col)
    for i, (dx, f) in enumerate(((.10, .92), (-.22, .74), (.28, .62), (-.05, .50), (.40, .40), (-.45, .36))):
        h = top * f; n = str(g.choice(['尖1', '尖3', '尖5', '条3'] if f > .55 else ['尖2', '尖5', '尖6', '尖1'])); k_ = q * g.uniform(.62, .85); lay.put(n, T44((x + dx * q, y - .10 - .22 * (1 - f), h), g.normal(0, .35), A(k_, k_, min(1.15 * k_, h / 1.5) * 1.15), g.normal(-.08, .03)), None)
    for _ in range(5): lay.put(g.choice(PILE), T44((x + g.normal(0, .9 * r), y - g.uniform(.1, .45), -.06), g.uniform(0, 6.3), .66 * q), None)


def tiers(lay, seed=75):
    """雕像脚下两层台：每层沿口搭着一圈碎布垂下来，面上堆着。"""
    g = rng(seed)
    for R, top, h, n, tilt in ((4.86, .84, .86, 46, -5), (3.90, 1.60, .74, 36, -7), (4.02, 2.02, .92, 40, -20), (3.58, 2.42, .95, 34, -36)):      # 后两圈压在裙摆上，裙子就化进碎布里
        for i in range(n):
            a = -math.pi * .72 + 1.44 * math.pi * (i + g.uniform(-.3, .3)) / n; f = tilt < -10; r = R + g.normal(.02, .15 if f else .05); o = A(p.S[0] + r * math.sin(a), p.S[1] - r * math.cos(a) * .98, p.STEP_H + top - (r - R) * .55 * f + g.normal(0, .08 if f else .04)); q = g.uniform(.62, 1.25) if f else 1; lay.put(g.choice(['帘1', '帘2', '帘3', '帘5'] + ['尖2', '尖4', '尖6'] * f), T44(o, a + g.normal(0, .22 if f else .10), A(.62 * q, .62 * q, h * q * g.uniform(.72, 1.08) / 1.15), math.radians(tilt + g.normal(0, 6 if f else 1))))
            if i % 2 == 0: q = r - g.uniform(.10, .55); lay.put(g.choice(PILE + ROLL), T44((p.S[0] + q * math.sin(a), p.S[1] - q * math.cos(a) * .98, o[2] - .06), a + g.normal(0, .5), g.uniform(.45, .75)))


def ground(side):
    """布山的底：顺着坡一道道的褶，从碎布缝里露出来也还是布。"""
    X, Y, Z = surface(side, .11 if side != '座' else .13); gx, gy = np.gradient(Z, X[1, 0] - X[0, 0]); a = np.arctan2(gy, gx); t = X * np.sin(a) - Y * np.cos(a); w = noise1(t * 4.6 + .6 * noise1(Z * 1.3, 51), 52) + .5 * noise1(t * 11 + noise1(Z * 2, 53), 54); steep = ss(.3, 1.2, np.hypot(gx, gy)); m = k.grid(np.stack([X, Y, Z - .15 + .13 * w * steep], -1), (.36 + .18 * w).ravel()); V, Q, _, C = m.arrays(); base = p.STEP_H if side == '座' else 0; ok = (Z.ravel() > base - .30) & wallmask(V[:, 0], V[:, 1]); return M().add(V, Q[ok[Q].any(1)], C)


def parts():
    P = {}; lay = Lay(5)
    for side in ('左', '右'): P['布山_底_' + side] = Part('碎布', [(ground(side), '灰绸')]); cover(lay, side, .47 if side == '左' else .52, 71 if side == '左' else 73, 1.0 if side == '左' else 1.02); [spire(lay, *q, side, 200 + 17 * i + (0 if side == '左' else 900)) for i, q in enumerate(SPIRES[side])]
    P['布山_底_座'] = Part('碎布', [(ground('座'), '灰绸')]); tiers(lay); P.update(lay.parts('布山')); return P


if __name__ == '__main__':
    import sys, time; t = time.time(); Q = parts(); print(sum(len(q.at or [0]) for q in Q.values()), '块', sum((2 * sum(map(len, m.Q)) + sum(map(len, m.T))) * len(q.at or [0]) for q in Q.values() for m, _ in q.meshes), '三角面', round(time.time() - t, 1), 's')
