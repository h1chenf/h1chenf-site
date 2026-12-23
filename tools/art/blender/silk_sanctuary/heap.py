"""两侧的碎布山：她几百年剪下来的绸子，从大拱的腿后面一直堆到后殿的墙根。左边那座近而陡，右边那座顺着墙斜着往里退。
底下是一张起伏的面，面上照坡度一块块摆碎布（库在 cloths.py）；高处的碎布挂在从殿顶垂下来的经线上，一层压一层，像一片雪里的树。"""
import math, numpy as np
import plan as p, kit as k, cloths, drape
from plan import A, Part
from kit import M, rng, ss, noise1, unit
from slope import FOOT, GOWN, SPIRES, inside, height, surface, wallmask
from cloths import Lay, T44, TALL, STRIP, PILE, COLORS


def drapes(side, seed, r0, big=1.0):
    """盖住整座布山的大块布：在坡上撒点，挨着往下淌，低的先摆、高的压在上头。近处小而密，远处大而疏。返回 (网格, 颜色)，和盖好以后的地形。"""
    g = rng(seed); X, Y, _ = surface(side, .1); G = drape.Ground((X.min() - 1, Y.min() - 1), (X.max() + 1, Y.max() + 1), lambda x, y: height(x, y, side)); P = np.c_[X.ravel(), Y.ravel()]; t = inside(P, FOOT[side]); ok = (t > .40) & wallmask(P[:, 0], P[:, 1]); P, t = P[ok], np.minimum(t[ok], 9); Q, R, L = [], [], {}
    for i in g.permutation(len(P)):
        r = r0 * (1 + .050 * max(P[i, 1] - 5, 0)) * (1 + .06 * t[i])
        if Q and (np.hypot(*(np.array(Q) - P[i]).T) < np.minimum(r, np.array(R))).any(): continue
        Q.append(P[i]); R.append(r); x, y = P[i]; z = big * (1 + .035 * max(y - 5, 0)); d = G.down(x, y); a = math.atan2(d[0], -d[1]) if np.hypot(*d) > .05 else g.uniform(-.6, .6); s = int(g.integers(1 << 20)); lay = L.setdefault(int(t[i] / .40), [])
        if g.random() < .08 and t[i] > 1.0: w = g.uniform(.35, .7) * z; e = A(math.cos(a), math.sin(a)) * w; lay.append((drape.swag, dict(a=P[i] - e + g.normal(0, .12, 2), b=P[i] + e + g.normal(0, .12, 2), D=g.uniform(.4, .8) * z, seed=s, m=int(g.integers(3, 6)), cap=.12 * z)))
        else: w = g.uniform(.9, 1.7) * z; lay.append((drape.fan, dict(x=x, y=y, L=g.uniform(1.4, 3.2) * z, seed=s, W=(g.uniform(.18, .50) * z, w), n=int(np.clip(round(w / z / g.uniform(.16, .26)), 4, 9)), head=a + g.normal(0, .75), turn=g.uniform(.7, 2.0), sway=g.uniform(.3, .8), cap=.15 * z, hem=float(g.random() < .86), res=8 if y > 13 else 13, step=.13 if y > 13 else .075)))
    for x, y, top, w in SPIRES[side]:                                                                                     # 每个尖：从半腰就有布接着往三面淌，和山连成一片
        t0 = float(inside(A((x, y)), FOOT[side])[0]); z = big * (1 + .035 * max(y - 5, 0)); d = G.down(x, y); a = math.atan2(d[0], -d[1]) if np.hypot(*d) > .05 else 0.; hi = max(top - float(G.at(x, y)), .6)
        for q, f in ((-1.0, .42), (.95, .36), (-.05, .55), (.5, .25), (-.5, .22)): b = a + q + g.normal(0, .18); H = min(hi * f * g.uniform(.8, 1.2), 2.2); L.setdefault(int(min(t0, 9) / .40) + 1, []).append((drape.fan, dict(x=x, y=y, L=g.uniform(1.6, 3.0) * z, seed=int(g.integers(1 << 20)), W=(.26 * w, g.uniform(.9, 1.5) * z), n=int(g.integers(5, 8)), head=b, sway=.45, cap=.14 * z, hem=float(g.random() < .8), drop=(H, .05 + .10 * (hi - H), .16 + .13 * hi), res=8 if y > 13 else 13, step=.13 if y > 13 else .075)))
    out = drape.build(G, [L[i] for i in sorted(L)]); return [(m, c) for m, c in zip(out, map(str, g.choice(COLORS, len(out), p=(.60, .32, .08)))) if m], G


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
    """雕像脚下：裙摆化进碎布里，一片片顺着往外淌，翻过两层石台的沿，拖到踏步上。"""
    g = rng(seed); X, Y, _ = surface('座', .1); G = drape.Ground((X.min() - 1.2, Y.min() - 1.2), (X.max() + 1.2, Y.max() + 1.2), lambda x, y: np.maximum(height(x, y, '座'), np.interp(np.hypot(x - p.S[0], (y - p.S[1]) / .98), *GOWN.T)))
    def ring(n, r0, r1, L0, L1, w0, w1, free, cap):
        """绕着雕像一圈往外淌的布：从离中轴 r0 到 r1 米的地方起头。单双数分两层，压着摆。"""
        S = []
        for i in range(n): a = (i + .5 + g.normal(0, .22)) / n * 5.0 - 2.5; r = g.uniform(r0, r1); w = g.uniform(w0, w1); S.append((drape.fan, dict(x=p.S[0] + r * math.sin(a), y=p.S[1] - r * math.cos(a) * .98, L=g.uniform(L0, L1), seed=int(g.integers(1 << 20)), W=(w * g.uniform(.25, .5), w), n=int(np.clip(round(w / g.uniform(.17, .25)), 4, 8)), head=a + g.normal(0, .25), turn=1.6, sway=.45, cap=cap, hem=float(g.random() > free), step=.09, res=12)))
        return [S[::2], S[1::2]]
    L = ring(30, 4.0, 4.5, 1.2, 2.0, 1.0, 1.6, .75, .13) + ring(28, 3.0, 3.6, 1.3, 2.3, 1.0, 1.7, .5, .13) + ring(30, 1.75, 2.5, 1.7, 3.4, .9, 1.7, .3, .12)
    R = drape.build(G, L); return [(m, c) for m, c in zip(R, map(str, g.choice(COLORS, len(R), p=(.86, .12, .02)))) if m]


def ground(side):
    """布山的底：顺着坡一道道的褶，从碎布缝里露出来也还是布。"""
    X, Y, Z = surface(side, .11 if side != '座' else .13); gx, gy = np.gradient(Z, X[1, 0] - X[0, 0]); a = np.arctan2(gy, gx); t = X * np.sin(a) - Y * np.cos(a); w = noise1(t * 4.6 + .6 * noise1(Z * 1.3, 51), 52) + .5 * noise1(t * 11 + noise1(Z * 2, 53), 54); steep = ss(.3, 1.2, np.hypot(gx, gy)); m = k.grid(np.stack([X, Y, Z - .15 + .13 * w * steep], -1), (.36 + .18 * w).ravel()); V, Q, _, C = m.arrays(); base = p.STEP_H if side == '座' else 0; ok = (Z.ravel() > base - .30) & wallmask(V[:, 0], V[:, 1]); return M().add(V, Q[ok[Q].any(1)], C)


def parts():
    P = {}; lay = Lay(5)
    for side in ('左', '右'): P['山布_底_' + side] = Part('碎布', [(ground(side), '灰绸')]); R, _ = drapes(side, 71 if side == '左' else 73, .36 if side == '左' else .42, .84 if side == '左' else 1.08); P.update(merged('山布_' + side, R)); [spire(lay, *q, side, 200 + 17 * i + (0 if side == '左' else 900)) for i, q in enumerate(SPIRES[side])]
    P['山布_底_座'] = Part('碎布', [(ground('座'), '灰绸')]); P.update(merged('山布_座', dais())); P.update(lay.parts('布山')); return P


if __name__ == '__main__':
    import sys, time; t = time.time(); Q = parts(); print(sum(len(q.at or [0]) for q in Q.values()), '块', sum((2 * sum(map(len, m.Q)) + sum(map(len, m.T))) * len(q.at or [0]) for q in Q.values() for m, _ in q.meshes), '三角面', round(time.time() - t, 1), 's')
