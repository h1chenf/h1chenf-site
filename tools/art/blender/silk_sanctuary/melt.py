"""凝住的蜡：从高窗窗台、柱头、大拱上灭了的小铁灯底下往下淌，贴着墙走，末端坠一滴。冷白的，不发光。
窗台那一片最厚，长的淌到窗下三四米，和垂着的经线混在一起，远看分不清是蜡还是线。"""
import math, numpy as np
import plan as p, kit as k, front
from plan import A, Part
from kit import M, rng, ss, noise1


def run_(p0, L, r, back, g):
    """一道淌下来的蜡：先从边沿翻下来，再贴回墙上往下走。back：从边沿退回墙面多远。"""
    n = max(8, int(L / .16)); u = np.linspace(0, 1, n); s = int(g.integers(1 << 20)); y = back * ss(0, min(.55 / L, .8), u); P = np.asarray(p0, float) + np.c_[.05 * L ** .5 * noise1(u * 2.1 * L ** .5, s), y, -L * u]; R = r * (1 - .42 * ss(0, .5, u)) * (1 + .12 * noise1(u * 5, s + 3)); e = u > 1 - .16 / L; R[e] = np.maximum(R[e], r * .78); return P, R, None, None


def sill(w, seed):
    """一扇窗的窗台：台面上积着厚厚一层，沿口一道道往下淌。"""
    g = rng(seed); u = np.linspace(-w / 2 + .1, w / 2 - .1, 40); C = [(np.c_[u, -.34 + .05 * noise1(u * 1.7, seed), 14.70 + .035 * noise1(u * 2.3, seed + 1)], 9 + 3 * noise1(u * 1.9, seed + 2), None, None), (np.c_[u, -.50 + .02 * noise1(u * 3, seed + 3), 14.62 + .03 * noise1(u * 3.1, seed + 4)], 6 + 2 * noise1(u * 2.7, seed + 5), None, None)]; x = -w / 2 + .15
    while x < w / 2 - .1: near = math.exp(-(x / (w * .28)) ** 2); L = .25 + (3.9 * near + .9) * g.random() ** 1.7; C.append(run_((x, -.54, 14.62), L, g.uniform(3.6, 7.2), .26, g)); x += g.uniform(.10, .30)
    return k.wax(C, 3.4, 7.0)


def capital(seed, r=.90, n=15):
    g = rng(seed); C = []
    for q in np.sort(g.uniform(-1.6, 1.6, n)): P, R, *_ = run_((0, 0, 0), .18 + 1.5 * g.random() ** 2.2, g.uniform(3.4, 6.2), .20, g); d = r - P[:, 1]; C.append((np.c_[d * math.sin(q) + P[:, 0], -.10 - d * math.cos(q), 17.60 + P[:, 2]], R, None, None))
    return k.wax(C, 3.4, 6.0)


def parts():
    m, c = M(), M(); C = p.columns()
    for j, (a, b, n) in enumerate(p.bays()):
        if n in p.WINDOWS: T = p.frame(a, b); m.put(sill(np.linalg.norm(b - a) - .9, 500 + n), lambda V, T=T: np.asarray(V) @ T[:3, :3].T + T[:3, 3])
    for i, q in enumerate(C):
        if i in (0, 1, 2, 3, 4, 5, 11, 12, 13, 14, 15, 16): d = p.BOSS - q if q[1] > p.BOSS[1] else A(p.AXIS - q[0], 0); c.put(capital(540 + i), k.move((*q, 0), 1, math.atan2(d[1], d[0]) + math.pi / 2))
    return {'蜡_窗台': Part('蜡', [(m, '蜡')]), '蜡_柱头': Part('蜡', [(c, '蜡')])}


if __name__ == '__main__':
    import time; t = time.time(); Q = parts(); [print(n, sum(2 * sum(map(len, m.Q)) + sum(map(len, m.T)) for m, _ in q.meshes)) for n, q in Q.items()]; print(round(time.time() - t, 1), 's')
