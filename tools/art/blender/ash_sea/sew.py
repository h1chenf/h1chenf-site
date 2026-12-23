"""壳上的针线：缝住的那一道、大裂口底下还拉着的几针、上头崩断了挂着的线头、兜帽边上的一圈跑线、缝的时候别着忘了拔的珠针。
线是烧焦的黑线，针是发乌的银。位置都照图上量的像素（plan.py 的写法），落点按真壳面算，壳改了会跟着走。"""
import os, sys, numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor_stage')]
import husk, plan as p
import kit as k
from kit import M, ss, unit, curve, noise1
TIES = [(903, 398, 1.05), (898, 421, .95), (891, 449, .90)]                                                  # 大裂口底下还拉得住的几针：图上哪儿、多粗
SNAP = [(926, 292), (962, 238), (1022, 176)]                                                     # 往上崩断的
BIG = (1037, 361), (994, 461)                                                                                # 横在缝线上的大珠针：头、尖
PINS = [((1028, 244), (1014, 287)), ((1176, 281), (1154, 314)), ((1154, 469), (1136, 511))]                  # 壳面上小一号的珠针：头、尖
OUT = [((1085, 29), (1090, 41)), ((1053, 59), (1057, 86)), ((1035, 74), (1040, 89)), ((948, 164), (954, 194)), ((879, 271), (888, 294)), ((899, 264), (906, 286)), ((840, 344), (859, 386)), ((809, 407), (819, 434)), ((1243, 420), (1226, 439))]          # 外形边上戳出来的：头、根
S = None
def shell():
    global S
    S = S or husk.Shell(); return S


def march(P, D, most=6.0):
    """从 P 顺着 D 走到碰着壳为止。"""
    P = np.atleast_2d(np.asarray(P, float)); D = np.broadcast_to(unit(D), P.shape); t = np.zeros(len(P))
    for _ in range(140): d = shell().eval(P + D * t[:, None])[:, 0]; t = np.minimum(t + np.maximum(d * .55, .003) * (d > .004), most)
    return P + D * t[:, None], t < most - 1e-3
def down(P, n, h=1.6): return march(np.atleast_2d(P) + np.atleast_2d(n) * h, -np.atleast_2d(n))[0]
def on(x, y):
    """图上的一点在真壳面上哪儿：(点, 朝外)。"""
    P, n = husk.cast(x, y); return march(P + unit(p.EYE - P) * 3.0, unit(P - p.EYE))[0], n


# ---------- 线和针 ----------
def thread(P, r, seed=0, taper=(0, 0), ply=3, n=12):
    """三股拧的线。P 是走的路；taper：头尾各有多长（米）收细成毛茬。"""
    P = curve(np.asarray(P, float), step=max(.05, r * .8)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; a = np.arange(n) * 2 * np.pi / n; sec = np.stack([np.cos(a), np.sin(a)], 1) * (1 + .20 * np.cos(ply * a))[:, None]
    R = r * (1 + .10 * noise1(s * 2.7, seed)); R = R * (ss(0, taper[0], s) * .9 + .1 if taper[0] else 1) * (ss(0, taper[1], s[-1] - s) * .9 + .1 if taper[1] else 1); T = unit(P[-1] - P[0]); return k.sweep(P, sec, up=(0, -1, 0) if abs(T[1]) < .8 else (0, 0, 1), scale=R, twist=s / r * .42)
def pin(a, b, r, ball):
    """珠针：a 是珠头，b 是尖。"""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); t = np.r_[0, .5, .8, .93, 1]; g = k.tube(a + (b - a) * t[:, None], r * np.array([1, 1, .92, .62, .12]), 10); q = np.linspace(-np.pi / 2, np.pi / 2, 9); o = k.lathe(np.stack([ball * np.cos(q), ball * np.sin(q)], 1), 14); g.put(o, k.move(a)); d = unit(a - b); e = unit(np.cross(d, (0, 1, .2))); g.put(k.lathe([(r * 1.9, -r * .8), (r * 2.1, 0), (r * 1.9, r * .8)], 12), k.frame(a - d * ball * 1.05, e, np.cross(d, e), d)); return g
def stitch(c, side, n, a, b, r, seed=0, rise=.075):
    """跨过缝的一针：c 是缝上一点，side 横着的方向，两边各走 a、b 米扎下去。返回 (线, 两个针眼)。"""
    A, B = down([c + side * a, c - side * b], [n, n]); m = (A + B) / 2; up = max(0, *((x - m) @ n for x in (A, B))); L = np.linalg.norm(A - B); return thread([A - n * .30, A + n * r * .55, A + (m - A) * .45 + n * (up * .6 + rise), B + (m - B) * .45 + n * (up * .6 + rise), B + n * r * .55, B - n * .30], r, seed), [A, B]


def parts():
    """{'焦线': 网格, '乌银': 网格}，外加所有针眼的位置（贴图上要画黑）。"""
    r_ = p.rng(21); w, s, holes = M(), M(), []
    # 缝住的那一道：一针挨一针，斜着，有几处来回缝了两遍；底下还有一根顺着缝走的线
    P, n = on(*np.array(p.SEAM, float).T); C = curve(P, step=.05); L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); N = int(L / 1.02); T = unit(np.gradient(C, axis=0)); path = []
    for i in range(N + 1):
        t = np.clip((i + .35 + r_.uniform(-.14, .14)) / (N + .7), 0, .999); j = int(t * len(C)); c = C[j]; nn = unit(n[np.argmin(np.linalg.norm(P - c, axis=1))]); T_ = T[j]; side = unit(np.cross(nn, T_)); tilt = r_.uniform(.12, .42); g = (.52 + .16 * r_.random()) * (1.12 - .35 * t)
        for q in ((tilt,) if i not in (2, 6, 7, 11) else (tilt, -tilt * 1.3)): m, h = stitch(c, unit(side + T_ * q), nn, g * r_.uniform(.9, 1.15), g * r_.uniform(.9, 1.15), .088 - .022 * t, i * 3 + int(q > 0)); w.put(m); holes += h
        path.append(c - nn * .10 + side * .05 * (-1) ** i)
    w.put(thread(path, .060, 5, (.3, .3)))
    # 大裂口底下还拉着的
    mid = np.array([[np.interp(y, *np.array(sorted((b, a) for a, b in e), float).T) for e in (p.CRACK_L, p.CRACK_R)] for _, y, _ in TIES])
    for i, ((x, y, f), (l, r)) in enumerate(zip(TIES, mid)):
        q, nq = on([l - 24 * f, r + 22 * f], [y + 7, y - 8]); nn = unit(nq.mean(0)); A, B = q; m = (A + B) / 2 + nn * (max(0, (A - B) @ nn / 2) + .30)
        w.put(thread([A - nq[0] * .4, A + nq[0] * .09, m, B + nq[1] * .09, B - nq[1] * .4], .125 * f, 40 + i)); holes += [A, B]
        q2, n2 = on([l - 17 * f, r + 27 * f], [y - 7, y + 6]); w.put(thread([q2[0] - n2[0] * .4, q2[0] + n2[0] * .09, m + nn * .12, q2[1] + n2[1] * .09, q2[1] - n2[1] * .4], .095 * f, 50 + i)); holes += [*q2]
    # 崩断的：两边各剩一截，细了、软了，贴着壳面弯弯扭扭往下挂，头上散成毛茬
    for i, (x, y) in enumerate(SNAP):
        l, r = (np.interp(y, *np.array(sorted((b, a) for a, b in e), float).T) for e in (p.CRACK_L, p.CRACK_R))
        for sgn, X, ln in ((-1, l - 20, r_.uniform(1.5, 2.4)), *(((1, r + 20, 2.6),) if i == 0 else ())):
            (A,), (na,) = on([X], [y + 3 * sgn]); u = np.linspace(0, 1, 9)[1:]; ex = X - sgn * 11 * u ** .5 * (1 - .4 * u) + 5.5 * ln * u * noise1(u * 4.2, 11 * i + (sgn > 0)); ey = y + 20.5 * ln * u ** 1.1; Q = [A - na * .4, A + na * .06]
            for a, b in zip(ex, ey): (q,), (nq,) = on([a], [b]); q = q if np.linalg.norm(q - Q[-1]) < 1.2 else Q[-1] + np.array([0, -.03, -ln / 8]); Q.append(q + nq * .05)
            w.put(thread(Q, .050, 60 + 2 * i + (sgn > 0), (0, .5))); holes.append(A); e = np.array(Q[-1]); d = unit(e - Q[-2])
            for j in range(3): v = d + r_.normal(0, .45, 3); w.put(thread([e - d * .2, e + v * .10, e + v * .22 + [0, 0, -.12]], .020, 70 + j, (0, .3), n=6))
    # 兜帽边上的跑线：离边一臂远，一针一针
    q = np.array(p.CRACK_L[2:-1], float); e = curve(np.c_[q, 0 * q[:, 0]], step=1.0)[:, :2]; t = unit(np.gradient(e, axis=0)); m = np.stack([t[:, 1], -t[:, 0]], 1); m *= -np.sign(m[:, :1] + 1e-9); e = e + m * (17 + 3 * noise1(np.arange(len(e)) * .02, 3))[:, None]; j = 6
    while j < len(e) - 20:
        ln = int(r_.uniform(11, 15)); a, b = e[j], e[j + ln]; (A, B), nn = on([a[0], b[0]], [a[1], b[1]]); nn = unit(nn.mean(0))
        if np.linalg.norm(A - B) < 1.6: w.put(thread([A - nn * .3, A + nn * .035, (A + B) / 2 + nn * .10, B + nn * .035, B - nn * .3], .052, j)); holes += [A, B]
        j += ln + int(r_.uniform(9, 13))
    # 珠针
    def lying(a, b, r, ball, hi, lo):
        (A, B), nn = on([a[0], b[0]], [a[1], b[1]]); s.put(pin(A + nn[0] * hi, B + nn[1] * lo, r, ball)); d = B - A; holes.extend(down([A + d * .32, A + d * .74], nn))
    lying(*BIG, .115, .30, .62, .26); [lying(a, b, .058, .155, .34, .12) for a, b in PINS]
    for a, b in OUT: (B,), (nb,) = on([b[0]], [b[1]]); s.put(pin(p.at(*a, B[1] - .35), B - unit(p.at(*a, B[1] - .35) - B) * .5, .050, .135)); holes.append(B)
    return {'焦线': w, '乌银': s}, np.array(holes)


if __name__ == '__main__':
    P, h = parts(); np.savez(f'{p.WORK}/针线.npz', 针眼=h, **{f'{n}|{a}': b for n, m in P.items() for a, b in zip('VQTC', m.arrays())}); print({n: (m.n, sum(map(len, m.Q)) + sum(map(len, m.T))) for n, m in P.items()}, '针眼', len(h))
