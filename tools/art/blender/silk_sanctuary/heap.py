"""两侧的碎布山：她几百年剪下来的绸子，从大拱的腿后面一直堆到后殿的墙根。左边那座近而陡，右边那座顺着墙斜着往里退。
底下是一张起伏的面，面上照坡度一块块摆碎布（库在 cloths.py）；高处的碎布挂在从殿顶垂下来的经线上，一层压一层，像一片雪里的树。"""
import math, numpy as np
import plan as p, kit as k, cloths, drape
from plan import A, Part
from kit import M, rng, ss, noise1, unit
from slope import FOOT, SPIRES, inside, height, surface, wallmask
from cloths import Lay, T44, TALL, STRIP, PILE, COLORS


def drapes(side, seed, r0):
    """盖住整座布山的大块布：在坡上撒点，挨着往下淌，低的先摆、高的压在上头。近处小而密，远处大而疏。返回 (网格, 颜色)，和盖好以后的地形。"""
    g = rng(seed); X, Y, _ = surface(side, .1); G = drape.Ground((X.min() - 1, Y.min() - 1), (X.max() + 1, Y.max() + 1), lambda x, y: height(x, y, side)); P = np.c_[X.ravel(), Y.ravel()]; t = inside(P, FOOT[side]); ok = (t > .40) & wallmask(P[:, 0], P[:, 1]); P, t = P[ok], np.minimum(t[ok], 9); Q, R, L = [], [], {}
    for i in g.permutation(len(P)):
        r = r0 * (1 + .050 * max(P[i, 1] - 5, 0)) * (1 + .06 * t[i])
        if Q and (np.hypot(*(np.array(Q) - P[i]).T) < np.minimum(r, np.array(R))).any(): continue
        Q.append(P[i]); R.append(r); x, y = P[i]; z = 1 + .035 * max(y - 5, 0); d = G.down(x, y); a = math.atan2(d[0], -d[1]) if np.hypot(*d) > .05 else g.uniform(-.6, .6); s = int(g.integers(1 << 20)); lay = L.setdefault(int(t[i] / .40), [])
        if g.random() < .22 and t[i] > 1.0: w = g.uniform(.5, .85) * z; e = A(math.cos(a), math.sin(a)) * w; lay.append((drape.swag, dict(a=P[i] - e + g.normal(0, .12, 2), b=P[i] + e + g.normal(0, .12, 2), D=g.uniform(.6, 1.1) * z, seed=s, m=int(g.integers(3, 6)), cap=.12 * z)))
        else: w = g.uniform(.9, 1.7) * z; lay.append((drape.fan, dict(x=x, y=y, L=g.uniform(1.4, 2.9) * z, seed=s, W=(g.uniform(.18, .50) * z, w), n=int(np.clip(round(w / z / g.uniform(.20, .32)), 4, 8)), head=a + g.normal(0, .42), sway=g.uniform(.2, .6), cap=.15 * z, hem=float(g.random() < .62), res=11 if y > 13 else 17, step=.13 if y > 13 else .075)))
    for x, y, top, w in SPIRES[side]:                                                                                     # 每个尖的脚下：布接着往三面淌，和山连成一片
        t0 = float(inside(A((x, y)), FOOT[side])[0]); z = 1 + .035 * max(y - 5, 0); d = G.down(x, y); a = math.atan2(d[0], -d[1]) if np.hypot(*d) > .05 else 0.
        for q in (-1.05, .95, -.05): b = a + q + g.normal(0, .18); L.setdefault(int(min(t0, 9) / .40) + 1, []).append((drape.fan, dict(x=x + .10 * math.sin(b), y=y - .10 * math.cos(b), L=g.uniform(1.5, 2.7) * z, seed=int(g.integers(1 << 20)), W=(.30 * w, g.uniform(.9, 1.4) * z), n=int(g.integers(4, 7)), head=b, sway=.4, cap=.15 * z, hem=float(g.random() < .7), res=11 if y > 13 else 17, step=.13 if y > 13 else .075)))
    out = drape.build(G, [L[i] for i in sorted(L)]); return [(m, str(g.choice(COLORS, p=(.60, .32, .08)))) for m in out], G


def merged(name, R):
    """同一种颜色的并成一件。"""
    out = {}
    for m, c in R: out.setdefault(c, M()).put(m)
    return {f'{name}_{c}': Part('碎布', [(m, c)]) for c, m in out.items()}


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


def dais(seed=75):
    """雕像脚下：两层石台让布盖严了。台沿上一块块翻下来，长短不一；台面上堆着；裙摆底下再往外淌出一圈，裙子就化进碎布里。"""
    g = rng(seed); X, Y, _ = surface('座', .1); G = drape.Ground((X.min() - .8, Y.min() - .8), (X.max() + .8, Y.max() + .8), lambda x, y: height(x, y, '座')); at = lambda r, a: A(p.S[0] + r * math.sin(a), p.S[1] - r * math.cos(a) * .98); new = lambda: int(g.integers(1 << 20))
    def rim(path, n, w, end):
        """绕着台沿翻下来的一圈。path：[(离中轴多远, 多高), ...]，从台面到台脚再摊出去；end：各停在路的第几个点。"""
        two = ([], []); C = k.curve(np.c_[A(*path), np.zeros(len(path))], 60)[:, :2]
        for i in range(n): a = (i + .5 + g.normal(0, .18)) / n * 4.9 - 2.45; m = int(np.interp(g.choice(end), [0, len(path) - 1], [0, 59])); r = C[:m, 0] + g.uniform(0, .03) + .07 * (i % 2); q = w * g.uniform(.72, 1.25); two[i % 2].append((drape.hang, dict(P=np.c_[p.S[0] + r * math.sin(a), p.S[1] - r * math.cos(a) * .98, C[:m, 1]], across=(math.cos(a), math.sin(a), 0), W=[(0, q * .7), (.45, q), (1, q * 1.12)], seed=new(), n=int(g.integers(4, 7)), zig=.20, cap=.11)))
        return list(two)
    lumps = lambda n, r0, r1, s0, s1: [(drape.lump, dict(zip('xy', at(g.uniform(r0, r1), g.uniform(-2.3, 2.3))), r=g.uniform(s0, s1), seed=new(), h=g.uniform(.35, .6))) for _ in range(n)]
    skirt = [(drape.fan, dict(zip('xy', at(g.uniform(2.2, 2.8), a)), L=g.uniform(1.5, 2.6), seed=new(), W=(g.uniform(.4, .8), g.uniform(1.0, 1.6)), n=int(g.integers(4, 7)), head=a + g.normal(0, .22), sway=.5, cap=.13, hem=float(g.random() < .5))) for a in (np.arange(26) + g.uniform(-.3, .3, 26)) / 26 * 4.9 - 2.45]
    L = rim(((4.05, 1.38), (4.62, 1.29), (4.84, 1.17), (4.94, .86), (5.00, .52), (5.14, .44), (5.55, .43)), 24, 1.25, (3.3, 3.7, 4.4, 5.2, 5.8, 6)) + [lumps(26, 4.1, 4.75, .16, .32) + lumps(20, 5.1, 5.6, .13, .26)] + rim(((3.05, 2.12), (3.58, 2.01), (3.82, 1.88), (3.91, 1.62), (3.98, 1.42), (4.12, 1.35), (4.5, 1.31)), 19, 1.20, (3.3, 3.8, 4.5, 5.4, 6)) + [skirt[::2], skirt[1::2], lumps(22, 2.9, 3.7, .16, .30)]
    return [(m, str(g.choice(COLORS, p=(.80, .16, .04)))) for m in drape.build(G, L)]


def ground(side):
    """布山的底：顺着坡一道道的褶，从碎布缝里露出来也还是布。"""
    X, Y, Z = surface(side, .11 if side != '座' else .13); gx, gy = np.gradient(Z, X[1, 0] - X[0, 0]); a = np.arctan2(gy, gx); t = X * np.sin(a) - Y * np.cos(a); w = noise1(t * 4.6 + .6 * noise1(Z * 1.3, 51), 52) + .5 * noise1(t * 11 + noise1(Z * 2, 53), 54); steep = ss(.3, 1.2, np.hypot(gx, gy)); m = k.grid(np.stack([X, Y, Z - .15 + .13 * w * steep], -1), (.36 + .18 * w).ravel()); V, Q, _, C = m.arrays(); base = p.STEP_H if side == '座' else 0; ok = (Z.ravel() > base - .30) & wallmask(V[:, 0], V[:, 1]); return M().add(V, Q[ok[Q].any(1)], C)


def parts():
    P = {}; lay = Lay(5)
    for side in ('左', '右'): P['山布_底_' + side] = Part('碎布', [(ground(side), '灰绸')]); R, _ = drapes(side, 71 if side == '左' else 73, .40 if side == '左' else .44); P.update(merged('山布_' + side, R)); [spire(lay, *q, side, 200 + 17 * i + (0 if side == '左' else 900)) for i, q in enumerate(SPIRES[side])]
    P['山布_底_座'] = Part('碎布', [(ground('座'), '灰绸')]); P.update(merged('山布_座', dais())); P.update(lay.parts('布山')); return P


if __name__ == '__main__':
    import sys, time; t = time.time(); Q = parts(); print(sum(len(q.at or [0]) for q in Q.values()), '块', sum((2 * sum(map(len, m.Q)) + sum(map(len, m.T))) * len(q.at or [0]) for q in Q.values() for m, _ in q.meshes), '三角面', round(time.time() - t, 1), 's')
