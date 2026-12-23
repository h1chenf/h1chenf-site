"""幕布上的零碎：黑幕和楣幕边上的荷叶边、白幕撕毛的边、收口处缠的布条和打的结、拉到墙上的绳、挂幕的杆和环。
都贴着 curtains.py 算好的布走，幕布重算了这里会自己跟上。"""
import math, numpy as np
import kit as k
from kit import M, A, ss, noise1, rng, unit, sweep, tube, lathe, rect, circle, curve
TOP = {'黑幕': 3.55, '白幕_左': 4.5, '白幕_右': 4.7, '后幕_左': 6.6, '后幕_右': 7.2}                    # 挂杆在哪个 y
# 收口在哪、布条拴到哪（台口柱背后，或者侧墙上）、收得多紧（和 curtains.py 里的半径一致）
TIE = {'黑幕_左': ((-8.45, 3.45, 4.75), (-8.34, 3.27, 4.98), .28), '黑幕_右': ((8.45, 3.45, 4.55), (8.34, 3.27, 4.80), .28), '白幕_左': ((-7.75, 4.45, 4.75), (-8.40, 3.40, 5.40), .50), '白幕_右': ((6.75, 4.6, 6.05), (9.70, 4.02, 6.95), .34), '后幕_左': ((-7.0, 6.6, 5.7), (-12.52, 6.9, 7.0), .32), '后幕_右': ((8.3, 7.2, 4.6), (12.52, 7.4, 5.6), .40)}


class Cl:
    """一幅算好的布：点、法线、边界。"""
    def __init__(s, name):
        z = np.load(f'{k.WORK}/cloth_{name}.npz'); s.X = z['X'].astype(float); s.T = z['T']; s.UV = z['UV']; s.W = float(z['W']); s.H = float(z['H'].max()); a, b, c = (s.X[s.T[:, i]] for i in range(3)); n = np.cross(b - a, c - a); s.N = np.zeros_like(s.X)
        for i in range(3):
            for j in range(3): s.N[:, j] += np.bincount(s.T[:, i], n[:, j], len(s.X))
        s.N = unit(s.N); E = np.sort(np.vstack([s.T[:, [0, 1]], s.T[:, [1, 2]], s.T[:, [2, 0]]]), 1); s.E, cnt = np.unique(E, axis=0, return_counts=True); s.rim = np.unique(s.E[cnt == 1])
    def edge(s, pick, key):
        """边界上的一段：点、切线、法线、朝外的方向。"""
        i = s.rim[pick(s.UV[s.rim])]; i = i[np.argsort(key(s.UV[i]))]; nb = np.zeros((len(s.X), 3)); c = np.zeros(len(s.X))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(nb, s.E[:, a], s.X[s.E[:, b]]); np.add.at(c, s.E[:, a], 1)
        P = s.X[i]; sm = lambda Q, r=2: np.stack([np.convolve(np.pad(Q[:, j], r, 'edge'), np.ones(2 * r + 1) / (2 * r + 1), 'valid') for j in range(3)], 1); P = sm(P, 1); T = unit(np.gradient(P, axis=0)); N = unit(sm(s.N[i])); O = P - nb[i] / c[i, None]; O = O - (O * T).sum(1, keepdims=True) * T - (O * N).sum(1, keepdims=True) * N; return P, T, N, unit(sm(unit(O)))


def along(P, *Q, step=.012):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, s[-1], step); f = lambda a: np.stack([np.interp(t, s, a[:, j]) for j in range(3)], 1); return t, f(P), *[unit(f(q)) for q in Q]


def ruffle(e, w=.13, wave=.125, amp=.036, seed=1, head=.03):
    """荷叶边：缝在边上，往外越张越开；缝线里侧还露一小圈。"""
    t, P, T, N, O = along(*e); ph = 2 * np.pi * (t / wave + .55 * noise1(t * 2.3, seed)); a = amp * (1 + .45 * noise1(t * 3.1, seed + 1)); wd = w * (1 + .14 * noise1(t * 1.7, seed + 2)); R, C = [], []
    for q in (-head / w, 0, .18, .42, .70, 1.0): z = abs(q) ** .8; R.append(P + N * (.010 + a * z * np.sin(ph + .5 * q))[:, None] + O * (wd * q)[:, None] + T * (a * .55 * z * np.cos(ph * 1.0 + 1.1))[:, None] - A(0, 0, .02) * q * q); C.append(1 + .10 * np.sin(ph) * z)
    G = np.stack(R, 1)[:, ::-1]; G[..., 2] = np.maximum(G[..., 2], .004); g = k.grid(G); g.C = [np.stack(C, 1)[:, ::-1].ravel()]; return g


def frayed(e, w=.07, seed=1):
    """撕毛的边：宽窄不一的一条。"""
    t, P, T, N, O = along(*e, step=.02); wd = np.clip(w * (.55 + .8 * noise1(t * 5.1, seed) + .7 * noise1(t * 13, seed + 1)) + 1.6 * w * np.clip(noise1(t * 1.9, seed + 2) - .55, 0, 1), .004, .2); wob = .35 * w * noise1(t * 7, seed + 3)
    return k.grid(np.stack([P + O * (wd * q)[:, None] + N * (wob * q * q)[:, None] + T * (.5 * wd * q * noise1(t * 9, seed + 4))[:, None] for q in (1.0, .5, 0)], 1))


def strip(P, w, seed=0, fold=.35, rag=.05, up=(0, -1, 0)):
    """垂下来的一条布：当中折一道，梢头撕得不齐。P 从上到下。"""
    P = curve(np.asarray(P, float), 22); n = len(P); T = unit(np.gradient(P, axis=0)); U = np.asarray(up, float); S = unit(np.cross(T, U)); F = np.cross(S, T); u = np.linspace(-1, 1, 7); t = np.linspace(0, 1, n); R = []
    for q in u: x = q * w / 2 * (.55 + .45 * ss(0, .35, t)) * (1 + .15 * noise1(t * 4, seed)); y = w * fold * (abs(q) - .5) * (1 - .3 * t) + .012 * noise1(t * 6 + q * 2, seed + 2); R.append(P + S * x[:, None] + F * y[:, None])
    R = np.stack(R, 1); R[-1] += np.stack([0 * u, 0 * u, -rag * np.abs(noise1(u * 3.1, seed + 5)) - .06 * w * u], 1); return k.grid(R)


def knot(c, r, seed=0, squash=(1.15, .85, 1.0)):
    """缠紧的一个布结：一圈圈勒出来的沟。"""
    th = np.linspace(0, np.pi, 15); ph = np.linspace(0, 2 * np.pi, 25)[:-1]; TH, PH = np.meshgrid(th, ph, indexing='ij'); q = 1 + .10 * np.sin(5 * TH + 2 * np.sin(PH + seed)) + .07 * np.sin(3 * PH + 4 * TH + seed); X = np.stack([np.sin(TH) * np.cos(PH), np.sin(TH) * np.sin(PH), np.cos(TH)], -1) * (r * q)[..., None] * A(*squash) + c
    n = len(ph); i = np.arange(14)[:, None]; j = np.arange(n)[None]; j2 = (j + 1) % n; return M().add(X.reshape(-1, 3), np.stack([i * n + j, i * n + n + j, i * n + n + j2, i * n + j2], -1).reshape(-1, 4))


def rope(P, r=.022, turns=9):
    """三股拧的绳。"""
    P = np.asarray(P, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); n = max(8, int(L / .03)); P = curve(P, n); a = np.arange(15) * 2 * np.pi / 15; sec = np.stack([np.cos(a), np.sin(a)], 1) * (r * (.80 + .20 * np.abs(np.cos(1.5 * a))))[:, None]; T = unit(P[-1] - P[0]); return sweep(P, sec, up=(0, 1, 0) if abs(T[2]) > .8 else (0, 0, 1), twist=np.linspace(0, 2 * np.pi * turns * L, n))


def tie(name, seed):
    """收口：布条绕三圈，朝镜头打个结，垂两条尾巴；另一头一根绳拉到墙上的铁环。返回 (布条, 绳, 铁件)。"""
    X = Cl(name).X; c, hook = map(lambda q: A(*q), TIE[name][:2]); near = 1.25 * TIE[name][2]; band, rp, iron = M(), M(), M(); B = X[np.linalg.norm(X - c, axis=1) < 1.6 * near]; d = np.linalg.svd(B - B.mean(0), full_matrices=False)[2][0]; d = d * np.sign(d[2]); e1 = unit(A(1, 0, 0) - d[0] * d); e2 = np.cross(d, e1); S = np.linspace(-.14, .14, 7); th = np.linspace(0, 2 * np.pi, 49)[:-1]; CC, RR = [], []
    for s in S:
        q = X[(np.abs((X - c) @ d - s) < .06) & (np.linalg.norm(X - c - s * d, axis=1) < near)]; m = q.mean(0); u = np.stack([(q - m) @ e1, (q - m) @ e2], 1); ang = np.arctan2(u[:, 1], u[:, 0]); r = np.hypot(*u.T); h = np.array([np.max(r * np.clip(np.cos(ang - t), 0, 1)) for t in th])                       # 每个方向上布伸到多远。只算收紧的那一把，旁边兜出去的不算，不然带子会空出一圈
        f = np.fft.rfft(h); f[6:] = 0; CC.append(m); RR.append(np.fft.irfft(f, len(th)))
    CC, RR = np.array(CC), np.array(RR); turns = 3; t = np.linspace(0, 1, 150); a0 = math.atan2(*(A(0, -1, 0) @ np.stack([e2, e1], 1))); a = a0 + 2 * np.pi * turns * t; s = -.09 + .18 * t + .012 * noise1(t * 7, seed); si = np.interp(s, S, np.arange(len(S))); i0 = np.clip(si.astype(int), 0, len(S) - 2); f = (si - i0)[:, None]; cc = CC[i0] * (1 - f) + CC[i0 + 1] * f; g = lambda i: np.interp(a % (2 * np.pi), np.r_[th, 2 * np.pi], np.r_[RR[i], RR[i][:1]]) if np.isscalar(i) else np.array([np.interp(x % (2 * np.pi), np.r_[th, 2 * np.pi], np.r_[RR[j], RR[j][0]]) for x, j in zip(a, i)])
    rad = g(i0) * (1 - f[:, 0]) + g(i0 + 1) * f[:, 0] + .012; O = e1 * np.cos(a)[:, None] + e2 * np.sin(a)[:, None]; P = cc + O * rad[:, None] + d * s[:, None] * 0 + d * ((s - (cc - c) @ d))[:, None]; band.put(sweep(P, np.c_[np.linspace(-1, 1, 7) * .042, .010 * np.cos(np.linspace(-1, 1, 7) * 4.5)].tolist() + np.c_[np.linspace(1, -1, 7) * .042, np.full(7, -.012)].tolist(), up=O))
    kp = P[0] + O[0] * .05; band.put(knot(kp, .085, seed)); w = kp + A(0, -.03, -.04)
    for j, (dx, L) in enumerate(((-.10, .62), (.09, .86))): band.put(strip([w, w + A(dx * .7, -.05, -.10), w + A(dx * 1.3, -.05, -.35 * L), w + A(dx * 1.1, -.02, -.7 * L), w + A(dx * 1.4, -.03, -L)], .13, seed + j))
    v = hook - c; v = v - (v @ d) * d; j = int(np.argmax((O @ v)[60:120])) + 60; p = P[j]; sag = A(0, 0, -.06 * np.linalg.norm(hook - p)); rp.put(rope([p - O[j] * .05, p + (hook - p) * .25 + sag * .8, p + (hook - p) * .6 + sag, hook])); rp.put(tube([hook + A(.055 * math.cos(q), 0, .055 * math.sin(q)) for q in np.linspace(0, 6.0, 14)], .020, 7, up=(0, 1, 0)))
    ring = A([.075 * math.cos(q) for q in np.linspace(0, 2 * np.pi, 21)[:-1]], [.0] * 20, [.075 * math.sin(q) for q in np.linspace(0, 2 * np.pi, 21)[:-1]]).T; iron.put(sweep(ring + hook + [0, 0, .04], circle(.012, 8), up=(0, 1, 0), closed=True)); wall = hook + unit(A(hook[0] * 1.0, 0, 0)) * .16 if abs(hook[0]) > 9 else hook + unit(A(np.sign(hook[0]) * 8.5 - hook[0], 3.02 - hook[1], 0)) * .16
    iron.put(tube([hook + [0, 0, .115], (hook + wall) / 2 + [0, 0, .115], wall + [0, 0, .115]], .017, 8, up=(0, 0, 1))); return band, rp, iron


def rods():
    """挂幕的杆，和幕布褶尖上的一只只铁环。"""
    rod, ring = M(), M()
    for y, z in ((3.55, 11.86), (4.5, 11.86), (4.7, 11.86), (6.6, 12.66), (7.2, 12.66)): rod.put(tube([(-9.5, y, z), (9.5, y, z)], .055, 10))
    c = np.linspace(0, 2 * np.pi, 21)[:-1]
    for n, z in (('黑幕_左', 11.86), ('黑幕_右', 11.86), ('白幕_左', 11.86), ('白幕_右', 11.86), ('后幕_左', 12.66), ('后幕_右', 12.66)):
        y0 = TOP.get(n, TOP['黑幕']); C = Cl(n); i = np.flatnonzero(C.UV[:, 1] > -.02); i = i[np.argsort(C.UV[i, 0])]; Y = C.X[i, 1]; s = np.sign(Y - Y.mean()); cut = np.flatnonzero(np.diff(s)) + 1
        for g in np.split(np.arange(len(i)), cut)[::2]: x = float(C.X[i[g], 0].mean()); ring.put(sweep(np.stack([0 * c + x, y0 + .095 * np.cos(c), z - .035 + .095 * np.sin(c)], 1), circle(.011, 7), up=(1, 0, 0), closed=True))
    return rod, ring


def parts():
    """{名字: (网格, 材质)}"""
    P = {}; lead = lambda C: C.edge(lambda q: q[:, 0] > C.W - 1e-4, lambda q: -q[:, 1])
    for i, n in enumerate(('黑幕_左', '黑幕_右')): C = Cl(n); P[n + '_花边'] = (ruffle(lead(C), .15, .13, .040, 11 + i), '花边')
    for i, n in enumerate(('楣幕_左1', '楣幕_左2', '楣幕_右1', '楣幕_右2')): C = Cl(n); P[n + '_花边'] = (ruffle(C.edge(lambda q: q[:, 1] < -.82 * C.H, lambda q: q[:, 0]), .12, .12, .034, 21 + i), '黑幕')
    for i, n in enumerate(('白幕_左', '白幕_右')): C = Cl(n); P[n + '_毛边'] = (frayed(lead(C), .075, 31 + i), '白幕')
    for i, n in enumerate(('后幕_左', '后幕_右')): C = Cl(n); P[n + '_毛边'] = (frayed(lead(C), .09, 41 + i), '灰幕' if n.endswith('左') else '黑幕')
    rp, iron = M(), M()
    for i, n in enumerate(TIE): b, r, o = tie(n, i); P[n + '_束带'] = (b, {'黑': '灰幕', '白': '白幕', '后': '灰幕'}[n[0]]); rp.put(r); iron.put(o)
    for i, (x, z) in enumerate(((-8.3, 9.74), (-6.5, 10.80), (-3.0, 11.5), (8.3, 9.74), (6.5, 10.72), (3.4, 11.5))):                                                               # 楣幕两兜之间：一个结，两条尾巴
        c = A(x, 2.98, z); m = P.setdefault('楣幕_结', (M(), '黑幕'))[0]; m.put(knot(c, .11, i))
        for j, (dx, L) in enumerate(((-.12, .75), (.10, 1.05))): w = c + A(0, -.04, -.05); m.put(strip([w, w + A(dx * .7, -.05, -.12), w + A(dx * 1.2, -.05, -.4 * L), w + A(dx, -.03, -.75 * L), w + A(dx * 1.3, -.04, -L)], .19, i * 3 + j))
    rod, ring = rods(); P['幕_拉绳'] = (rp, '拉绳'); P['幕_铁环'] = (iron.put(ring), '旧银深'); P['幕_挂杆'] = (rod, '墙骨'); return P


if __name__ == '__main__':
    for n, (m, x) in parts().items(): V, Q, T, _ = m.arrays(); print(n, x, len(V), '点', V.min(0).round(2), V.max(0).round(2), '有坏点' if not np.isfinite(V).all() else '')
