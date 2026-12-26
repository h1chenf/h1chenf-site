"""肋柱：一根肋是一束石柱并成的，柱和柱当中一道道深缝，光一照才是一条亮一条黑。从墙脚往上翻到顶，越往上越细。"""
import math, numpy as np
import plan as p, kit as k
from kit import ss, unit, fbm
A = p.A
RODS = [(0, .60, .235)] + [(t * x, y, q) for x, y, q in ((.415, .40, .205), (.775, .05, .185), (.225, .615, .050), (.615, .265, .045)) for t in (-1, 1)]          # 截面：(横, 往外, 粗)，米。粗的五根，缝里各塞一根细的
HALF = [(.0, .22, .200), (.36, .02, .165), (-.33, .03, .120), (.195, .235, .045), (-.175, .195, .045)]          # 分叉出去的那一把：靠外的一根粗，里头的细
CORE = (0, -.12, .52)


def section(tol=.011, rods=None, core=None):
    """截面的外沿：从左往右走一圈，缝都开着。粗的几根正面起一道浅浅的棱，光一照是一条亮线。返回 (横, 往外)。"""
    import cv2
    rods, core = rods or RODS, core or CORE; o = A(0, -.75); t = np.linspace(-1.42, 1.42, 1700); D = np.stack([np.sin(t), np.cos(t)], 1); R = np.zeros(len(t))
    for j, (a, b, r) in enumerate([*rods, core]):
        c = A(a, b) - o; m = D @ c; q = r * r - (c @ c - m * m); h = np.where(q > 0, m + np.sqrt(np.maximum(q, 0)), 0)
        if r > .10 and j < len(rods): f = (D @ A(c[1], -c[0]) / np.linalg.norm(c)) * np.linalg.norm(c) / r; h = np.where(q > 0, h + .11 * r * np.clip(1 - np.abs(f - .1 * np.sign(a)) / .34, 0, 1), 0)
        R = np.maximum(R, h)
    P = o + D * R[:, None]; return cv2.approxPolyDP(P.astype(np.float32)[:, None], tol, False)[:, 0].astype(float)


def fork(i): from lace import FORK; return FORK[i]
def girth(z, i): return (1.0 + .20 * ss(5.5, 8.5, i) - .10 * ss(6, fork(i), z)) * (1 + .20 * np.exp(-np.maximum(z - p.DADO, 0) / 1.3))          # 有多粗：脚下撑开一点；远处的几根本来就更粗


def bundle(S, C, a, n, G, seed):
    """一把柱顺着中线扫过去。S：截面，C：中线，a、n：横着和朝外的方向，G：多粗。"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; V = C[:, None] + (a[:, None] * S[None, :, :1] + n[:, None] * S[None, :, 1:]) * np.asarray(G)[:, None, None]; e = np.gradient(S, axis=0); e = unit(np.c_[-e[:, 1], e[:, 0]]); e = e * np.sign((e * (S - A(0, -.3))).sum(1).mean()); N = unit(a[:, None] * e[None, :, :1] + n[:, None] * e[None, :, 1:]); V = V + N * (.018 * fbm(V * A(2.6, 2.6, .8), seed, 3))[..., None]; m = k.grid(V); W, F, _ = m.tris(); f = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]]); F = F if (f * N.reshape(-1, 3)[F[:, 0]]).sum() > 0 else F[:, ::-1]; return W, F, np.stack(np.broadcast_arrays(s[None], C[:, None, 2]), -1).reshape(-1, 2)
def limbs(i):
    """第 i 根大肋分叉出去的两把：[(间, 沿墙的位置, 高)]，往左右各抛一道弧，和旁边那根肋抛过来的碰头。"""
    from lace import arc
    o = []; zf = fork(i)
    for t in (-1, 1):
        j = i if t > 0 else i - 1
        if not 0 <= j < p.NR - 1: continue
        W, Z = p.wide(j), float(p.top(j + .5)); z1 = min(Z, zf + 1.75 * W); q = np.vstack([np.c_[np.full(8, .34), np.linspace(zf - 7, zf - .7, 8)], arc(.34, zf, W / 2 - .05, z1, 62, 24)]); x = q[:, 0]; keep = q[:, 1] < Z; o.append((j, t, (x / W if t > 0 else 1 - x / W)[keep] + j, q[keep, 1]))
    return o


def rib(i, fine=1.0):
    """一根大肋：到 fork(i) 那么高分成三股，当中一股细下去接着往上，两边各抛出去一把。返回 (点, 三角, 朝向, 纹)；纹：绕着肋几米、高。"""
    S = section(.012 / fine); Z, zf = float(p.top(i)), fork(i); z = np.unique(np.r_[np.arange(p.DADO - .5, 9, .6 / fine), np.arange(9, Z, 1.25 / fine), zf - .6, zf + 1, zf + 2.2, Z]); n, t, a = p.facing(np.full(len(z), float(i)), z); out = [bundle(S, p.wall(i, z, p.PROUD) - n * (.50 * ss(zf - .8, zf + 4.5, z))[:, None], a, n, girth(z, i) * (1 - .52 * ss(zf - .8, zf + 4.5, z)), 40 + i)]
    H = section(.012 / fine, HALF, (0, -.16, .26))
    for j, t, s, z in limbs(i): C = p.wall(s, z, p.PROUD + .02); n, _, a = p.facing(s, z); T = unit(np.gradient(C, axis=0)); n = unit(n - T * (n * T).sum(1)[:, None]); a = np.cross(n, T) * np.sign((np.cross(n, T) * a).sum(1))[:, None]; q = np.zeros(len(z), bool); q[ribs_keep(C, .03 / fine, 2.2)] = True; out.append(bundle(H * [t, 1] if t > 0 else (H * [t, 1])[::-1], (C - n * (.34 * ss(zf + .5, zf - 3, z))[:, None])[q], a[q], n[q], (girth(np.minimum(z, zf), i) * (1.0 - .22 * ss(zf, z[-1], z)))[q], 60 + i))
    m = k.M(); [m.add(V, F) for V, F, _ in out]; V, F, _ = m.tris(); return V, F, None, np.vstack([x for *_, x in out])
def ribs_keep(C, tol, long): return thin(C, tol, long)


def tube(C, n, r, m=7, span=112, squash=1.0):
    """一根细柱：只做朝外的大半圈，背后贴着墙看不见。C：中线，n：朝外，r：粗。返回网格。"""
    T = unit(np.gradient(C, axis=0)); n = unit(n - T * (n * T).sum(1)[:, None]); b = np.cross(T, n); t = np.radians(np.linspace(-span, span, m)); r = np.broadcast_to(r, (len(C),))[:, None, None]; return k.grid(C[:, None] + r * (n[:, None] * np.cos(t)[None, :, None] * squash + b[:, None] * np.sin(t)[None, :, None]))
def thin(P, tol=.02, long=1.6):
    """一根线上直的地方少留点，弯的地方多留。"""
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        q = P[a:b + 1]; d = q[-1] - q[0]; e = q - q[0]; e = e - np.outer(e @ d / max(d @ d, 1e-9), d); h = np.linalg.norm(e, axis=1); j = int(h.argmax())
        if h[j] < tol and np.linalg.norm(d) < long: continue
        j = j if h[j] >= tol else (b - a) // 2; j = min(max(j, 1), b - a - 1); keep[a + j] = True; todo += [(a, a + j), (a + j, b)]
    return np.nonzero(keep)[0]


def sprays(i, fine=1.0):
    """两根大肋当中的小肋：三根并着的柱，到 lace.low 那么高散开：左右两根顺着尖拱弯过去，慢慢化进拱里；当中一根往上接主干。返回 (点, 三角, 朝向, 纹)。"""
    from lace import tips, trunk, low, arc, MINOR
    W = p.wide(i); c = W * MINOR.get(i, .5); zf = low(i); g = k.M(); m = 9 if fine > .6 else 7; (_, bl, (ml, hl), (_, sl)), (ar, _, (mr, hr), (sr, _)) = tips(i)
    for x, o, r in ((0, .30, .165), (-.225, .17, .125), (.225, .17, .125), (-.115, .285, .032), (.115, .285, .032)):
        z = np.linspace(p.SILL - .5, zf - .8, 7); q = np.c_[np.full(7, c + x), z]
        if abs(x) > .2: b, s0, tm, th = (bl, sl, ml, hl) if x < 0 else (ar, sr, mr, hr); q = np.vstack([q, (lambda C: C[:15])(arc(b, s0, tm, th, 70, 20))]); q[:7, 0] += (b - c - x) * ss(zf - 3, zf - .3, z)
        else: z = np.linspace(zf, zf + 5, 7); q = np.vstack([q, np.c_[trunk(i, z) + x * ss(zf + 5, zf, z), z]])
        R = np.full(len(q), r) * (1 - .30 * ss(zf, zf + 4, q[:, 1])); s = q[:, 0] / W + i; O = o - .32 * ss(zf - .5, float(q[-1, 1]), q[:, 1]); C = p.wall(s, q[:, 1], O); n = p.facing(s, q[:, 1])[0]; g.put(tube(C, n, R, m, 125))
    V, F, _ = g.tris(); return V, F, None, np.c_[np.full(len(V), -1.0), V[:, 2]]


def dado(step=.62):
    """墙脚的矮墙和窗台：一圈线脚。返回 (点, 三角)。纹样另外贴（lace.Sheet）。"""
    s = np.linspace(0, p.NR - 1, int(sum(p.wide(i) for i in range(p.NR - 1)) / step)); prof = [(1.02, p.DADO - .05), (1.02, 1.50), (.98, 1.56), (.72, 1.70), (.66, 1.78), (.66, 2.98), (.72, 3.04), (.80, 3.08), (.84, 3.20), (1.00, 3.28), (1.03, 3.34), (1.03, 3.46), (.99, 3.50), (.40, 3.53), (-.45, 3.53), (-.45, 2.6)]; m = k.grid(np.stack([p.wall(s, np.full(len(s), z), o - .15) for o, z in prof], 1)[:, ::-1]); V, F, _ = m.tris(); return V, F
def blind(i):
    """矮墙上的一排盲拱。"""
    import lace
    W = p.wide(i); a, b = 1.25, W - 1.25; n = max(3, round((b - a) / .74)); w = (b - a) / n; L = []
    for j in range(n):
        x = a + (j + .5) * w; L += [(np.vstack([lace.stem(x + t * w / 2, 1.76, 2.3, 4), lace.arc(x + t * w / 2, 2.34, x, 2.90, 72, 8)]), .034, .05) for t in (-1, 1)]; L += [(q, .020, .03) for q in lace.foils(x, 2.40, w * .34, 3, math.pi / 2)]
    s = lace.Sheet(W, 1.7, 3.0, .012, .05); [s.bar(P, r, m) for P, r, m in L]; Q, up, G, F = s.cut(tol=.012, long=.4, step=.2, small=.002); u = i + Q[:, 0] / W; n_, t, d = p.facing(u, Q[:, 1]); N = unit(np.where((up == 0)[:, None], d * G[:, :1] + t * G[:, 1:] + .35 * n_, n_)); return p.wall(u, Q[:, 1], .515 + 1.1 * up + .02), F, N, np.c_[np.where(up == 0, 0, 1.0), Q[:, 1]]


if __name__ == '__main__': S = section(); print(len(S), '点一圈'); V, F, *_ = rib(3); print(len(F), '面')
