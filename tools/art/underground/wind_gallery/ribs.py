"""肋柱：一根肋是一束石柱并成的，柱和柱当中一道道深缝，光一照才是一条亮一条黑。从墙脚往上翻到顶，越往上越细。"""
import math, numpy as np
import plan as p, kit as k
from kit import ss, unit, fbm
A = p.A
RODS = [(0, .62, .19)] + [(t * x, y, r) for x, y, r in ((.29, .51, .145), (.545, .33, .130), (.76, .09, .120), (.155, .625, .045), (.425, .46, .042), (.665, .235, .040)) for t in (-1, 1)]          # 截面：(横, 往外, 粗)，米。粗的七根，缝里各塞一根细的
CORE = (0, -.12, .52)


def section(tol=.011):
    """截面的外沿：从左往右走一圈，缝都开着。返回 (横, 往外)、朝向、每一点离最近那根柱的脊几成。"""
    o = A(0, -.75); t = np.linspace(-1.42, 1.42, 1500); D = np.stack([np.sin(t), np.cos(t)], 1); R = np.zeros(len(t)); w = np.zeros(len(t), int)
    for j, (a, b, r) in enumerate([*RODS, CORE]):
        c = A(a, b) - o; m = D @ c; q = r * r - (c @ c - m * m); h = np.where(q > 0, m + np.sqrt(np.maximum(q, 0)), 0); w = np.where(h > R, j, w); R = np.maximum(R, h)
    P = o + D * R[:, None]; import cv2; q = cv2.approxPolyDP(P.astype(np.float32)[:, None], tol, False)[:, 0].astype(float); return q


def girth(z, i): return (1.0 - .44 * ss(6, p.top(i), z)) * (1 + .20 * np.exp(-np.maximum(z - p.DADO, 0) / 1.3))          # 有多粗：脚下撑开一点，越往上越细


def rib(i, fine=1.0):
    """一根肋。返回 (点, 三角, 朝向, 纹)；纹：绕着肋几米、高。"""
    S = section(.011 / fine); Z = float(p.top(i)); z = np.r_[np.arange(p.DADO - .5, 20, .55 / fine), np.arange(20, Z, 1.3 / fine), Z]; n, t, a = p.facing(np.full(len(z), float(i)), z); C = p.wall(i, z, p.PROUD); G = girth(z, i); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]
    V = C[:, None] + (a[:, None] * S[None, :, :1] + n[:, None] * S[None, :, 1:]) * G[:, None, None]; e = np.gradient(S, axis=0); e = unit(np.c_[-e[:, 1], e[:, 0]]); e = e * np.sign((e * (S - A(0, -.3))).sum(1).mean()); N = unit(a[:, None] * e[None, :, :1] + n[:, None] * e[None, :, 1:]); V = V + N * (.020 * fbm(V * A(2.6, 2.6, .8), 40 + i, 3))[..., None]; m = k.grid(V); W, F, _ = m.tris(); f = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]]); F = F if (f * N.reshape(-1, 3)[F[:, 0]]).sum() > 0 else F[:, ::-1]
    return W, F, None, np.stack(np.broadcast_arrays(s[None], z[:, None]), -1).reshape(-1, 2)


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


# 贴着肋往上走、到一定高度分出去的细柱：几根一把，在两根肋当中碰头，成一道尖拱；碰了头再穿过去，搭到对面那根肋上
def shoots(i):
    """第 i 间里从左右两根肋上分出来的细柱。返回 [(线 (x, z), 粗, 靠外多少)]，x 从左边那根肋的中线量起。"""
    from lace import arc, sway, stem
    g = k.rng(900 + i); W, Z = p.wide(i), float(p.top(i + .5)); c = W / 2; o = []; u = lambda s: g.uniform(-s, s); a = 5.7 + u(.3); b = 12.7 + u(.7); L = []
    while a < Z - 4: L.append((a, min(b, Z + 2))); a, b = b + 2.6 + u(.6), b + 13.4 + u(1.0)
    n = len(L); G = lambda z: girth(z, i); slot = lambda j: .95 + .36 * (n - 1 - j)          # 越早分出去的越靠边
    for j, (a, b) in enumerate(L):
        r = .115 - .008 * j
        for h in (0, 1):          # 一把两根，挨着
            x0 = lambda z: (slot(j) + (h - .5) * .19) * G(z); z = np.arange(p.SILL - .5, a, .5); q = np.vstack([np.c_[x0(z), z], arc(float(x0(a)), a, c + (.10 - h * .20), b + (.12 if h else -.10), 74, 26)]); out = np.r_[.30 - .13 * (n - 1 - j) * np.ones(len(z)), np.linspace(.30 - .13 * (n - 1 - j), .10, 26)] - .06 * h
            for flip in (0, 1): o.append((np.c_[W - q[:, 0], q[:, 1]] if flip else q, np.r_[np.full(len(z), r), np.linspace(r, r * .72, 26)], out + .03 * flip))
        far = float((slot(j + 1) if j + 1 < n else .9) * G(b + 6)); q = np.vstack([arc(c, b - .25, c + .02, b, 30, 3)[:1], sway(c, b - .1, W - far, min(b + 6.4 + u(.4), Z), 18)])
        for flip in (0, 1): o.append((np.c_[W - q[:, 0], q[:, 1]] if flip else q, np.linspace(r * .78, r * .55, len(q)), np.linspace(.10, .04, len(q)) + .03 * flip))
    zs, zb = 5.0, 8.9 + u(.3); e = float((slot(0) + .15) * G(6)); m = (e + c) / 2 + .05          # 底下那扇大窗里再套两扇小的：当中一根中梃分成两股
    for flip in (0, 1):
        F = (lambda q: np.c_[W - q[:, 0], q[:, 1]]) if flip else (lambda q: q)
        o += [(F(np.vstack([stem(c - .075, p.SILL - .3, zs, 5)[:-1], arc(c - .075, zs, m, zb, 72, 18)])), np.linspace(.085, .062, 22), np.full(22, .06)), (F(arc(e, zs + .3, m, zb, 72, 18)), np.linspace(.075, .062, 18), np.full(18, .02)), (F(sway(m, zb - .1, c + (.05 if flip else -.05), L[0][1] - 1.1, 12)), np.linspace(.062, .048, 12), np.full(12, .02))]
    return o
def sprays(i, fine=1.0):
    """把上面那些线变成一根根细柱。返回 (点, 三角, 朝向, 纹)。"""
    W = p.wide(i); g = k.M(); m = 7 if fine > .6 else 5
    for P, r, o in shoots(i):
        P = np.asarray(P, float); P = P + .05 * np.c_[fbm(np.c_[P / 3.1, np.full(len(P), 3.3 * i)], 21, 2), np.zeros(len(P))]; s = np.clip(P[:, 0] / W, -.35, 1.35) + i; C = p.wall(s, P[:, 1], o); n = p.facing(s, P[:, 1])[0]; q = thin(np.c_[C, 3 * np.asarray(r)], .016 / fine); g.put(tube(C[q], n[q], np.asarray(r)[q], m))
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
