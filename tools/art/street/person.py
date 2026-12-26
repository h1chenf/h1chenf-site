"""门口那个普通人：1.72 米，及膝的外套、围巾、长裤、靴子、短头发，两手垂着，脸稍稍转向街口。
坐标：两脚当中是原点，脸朝 -Y，Z 朝上，米。每样一份 (点, 面, 属性)。"""
import math, numpy as np
import kit as k, house as h
from house import A, disc, face, join, loft, solid, tone
from kit import fbm, ss, unit


# ---------- 拿距离场捏头和手 ----------
def cone(P, a, b, r0, r1):
    a, b = A(*a), A(*b); d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)
def egg(P, c, r): r = A(*r); q = (P - A(*c)) / r; n = np.linalg.norm(q, axis=-1); return (n - 1) * n / np.maximum(np.linalg.norm(q / r, axis=-1), 1e-9)
def soft(a, b, w): t = np.clip(w - np.abs(a - b), 0, None) / w; return np.minimum(a, b) - t * t * w * .25
def cut(a, b, w): return -soft(-a, b, w)
def mesh(f, lo, hi, step, tris):
    lo, hi = A(*lo), A(*hi); n = np.ceil((hi - lo) / step).astype(int) + 1; G = lo + np.stack(np.meshgrid(*[np.arange(m) for m in n], indexing='ij'), -1) * step; V, F = k.nets(f(G)); V = lo + V * step; V, F, _ = k.slim(V, F, tris, agg=3); return V, k.outward(V, F), tone(V)


def _skull(P): return egg(P, (0, .012, 1.622), (.076, .096, .100))
def _head(P):
    d = soft(_skull(P), egg(P, (0, -.026, 1.566), (.055, .064, .058)), .035); d = soft(d, cone(P, (-.032, -.078, 1.643), (.032, -.078, 1.643), .013, .013), .020)
    for s in (-1, 1): d = cut(d, np.linalg.norm(P - A(s * .031, -.103, 1.624), axis=-1) - .016, .018); d = soft(d, egg(P, (s * .040, -.068, 1.598), (.020, .018, .016)), .022); d = soft(d, egg(P, (s * .031, -.081, 1.623), (.0135, .0125, .0095)), .004); d = soft(d, egg(P, (s * .078, .014, 1.608), (.009, .019, .030)), .010)          # 眼窝、颧骨、眼珠、耳朵
    d = soft(d, cone(P, (0, -.086, 1.632), (0, -.110, 1.596), .0085, .0125), .012); d = soft(d, cone(P, (-.013, -.098, 1.591), (.013, -.098, 1.591), .009, .009), .008); d = soft(d, egg(P, (0, -.088, 1.566), (.024, .012, .010)), .010); d = cut(d, cone(P, (-.021, -.104, 1.567), (.021, -.104, 1.567), .0028, .0028), .005); d = soft(d, np.linalg.norm(P - A(0, -.076, 1.536), axis=-1) - .017, .022); return soft(d, cone(P, (0, .010, 1.56), (0, .030, 1.41), .050, .062), .030)
def _hair(P):
    d = egg(P, (0, .020, 1.634), (.086, .104, .104)) + .0035 * np.sin(P[..., 0] * 300 + 6 * np.sin(P[..., 2] * 40)) * ss(1.60, 1.70, P[..., 2]); line = P[..., 1] + .086 - 1.25 * np.clip(1.700 - .10 * np.abs(P[..., 0]) - P[..., 2], 0, None) - .006 * np.sin(P[..., 0] * 95 + 1); return np.maximum(np.maximum(d, -line * .6), 1.548 - P[..., 2])
def _hand(P):          # 手腕在原点，手指朝 -Z，掌心朝 +X
    d = egg(P, (0, -.002, -.050), (.017, .038, .050))
    for i, (y, l) in enumerate(((-.030, .066), (-.010, .078), (.010, .074), (.029, .058))): a = (.004, y * .9, -.082); b = (.016 + .003 * i, y, -.082 - l * .55); c = (.036 + .003 * i, y * .95, -.082 - l); d = soft(d, np.minimum(cone(P, a, b, .0105, .0095), cone(P, b, c, .0095, .0078)), .006)
    return soft(soft(d, np.minimum(cone(P, (.004, -.028, -.030), (.022, -.046, -.062), .013, .011), cone(P, (.022, -.046, -.062), (.034, -.046, -.092), .011, .009)), .012), cone(P, (0, 0, .03), (0, 0, -.02), .024, .023), .015)


# ---------- 衣服 ----------
def coat():
    Z = A(1.455, 1.440, 1.415, 1.375, 1.31, 1.22, 1.12, 1.035, 1.00, .965, .90, .82, .73, .64, .56, .505); RX = A(.074, .100, .160, .196, .208, .200, .188, .180, .177, .182, .196, .209, .222, .234, .244, .250); RY = A(.070, .080, .094, .108, .124, .128, .123, .119, .118, .123, .137, .149, .160, .170, .178, .183); z = np.linspace(Z[0], Z[-1], 46); rx, ry = np.interp(-z, -Z, RX), np.interp(-z, -Z, RY); n = 72; a = np.linspace(0, 2 * np.pi, n + 1) - np.pi / 2; low = ss(.98, .52, z)[:, None]; mid = np.exp(-((z - 1.01) / .05) ** 2)[:, None]
    fold = low ** 2 * (.050 * np.cos(9 * a[None] + 1.3 + .8 * np.sin(z * 7)[:, None]) + .026 * np.cos(17 * a[None] + z[:, None] * 5)) + mid * .018 * np.cos(23 * a[None] + 4 * np.sin(a[None] * 2)); lap = (a + np.pi / 2 > .13) * np.clip((2.6 - (a + np.pi / 2)) / 2.0, 0, 1); r = 1 + fold + .062 * lap[None] * ss(1.45, 1.38, z)[:, None]          # 右边压着左边，前面看得见一道衣襟
    wob = .006 * fbm(np.stack(np.broadcast_arrays(np.cos(a)[None] * 2, np.sin(a)[None] * 2, z[:, None] * 5), -1), 3, 3); X = np.stack([(rx[:, None] * r + wob) * np.cos(a), (ry[:, None] * r + wob) * np.sin(a) + .010 - .015 * ss(1.0, .5, z)[:, None], np.repeat(z[:, None], n + 1, 1) + .012 * low * np.cos(9 * a + 1.3)], -1); X[:, -1] = X[:, 0]; V, F, C = solid(k.grid(X)); return V, h.right(V, F), C
def sleeve(s):
    P = A((s * .138, .012, 1.366), (s * .190, .012, 1.338), (s * .218, .016, 1.25), (s * .238, .020, 1.14), (s * .243, .008, 1.05), (s * .246, -.022, .955), (s * .246, -.038, .905)); P = k.spline(P, 5); n = len(P); u = np.linspace(0, 1, n); w = np.interp(u, (0, .12, .45, .56, .9, 1), (.044, .067, .060, .058, .052, .055)); w = w * (1 + .055 * np.sin(u * 60) * np.exp(-((u - .55) / .16) ** 2) + .04 * np.sin(u * 75 + 1) * ss(.75, .95, u)); return loft(P, disc(1.0, 14), (0, 1, 0), w)
def legs():
    L = []
    for s, f in ((-1, .012), (1, -.030)): P = k.spline(A((s * .080, .010, .66), (s * .088, .004 + f * .4, .50), (s * .094, .018 + f, .28), (s * .097, .030 + f, .14)), 7); u = np.linspace(0, 1, len(P)); L.append(loft(P, disc(1.0, 14), (0, 1, 0), np.interp(u, (0, .3, .75, 1), (.086, .076, .066, .070)) * (1 + .035 * np.sin(u * 40) * ss(.55, .9, u))))
    return join(L)
def boots():
    L = []
    for s, f, t in ((-1, .012, -.16), (1, -.030, .20)):
        c, d = math.cos(t), math.sin(t); y = A(.074, .072, .055, .02, -.03, -.09, -.145, -.185, -.200, -.204); w = A(.004, .030, .036, .038, .036, .043, .046, .036, .020, .003); top = A(.030, .085, .105, .118, .100, .072, .058, .046, .034, .023); rows = [np.c_[w_ * np.cos(q := np.linspace(0, np.pi, 9)) * 1.0, 0 * q + y_, .022 + (t_ - .022) * np.sin(q) ** .75] for w_, t_, y_ in zip(w, top, y)]; X = np.stack(rows); parts = [face(X, (0, 0, 1)), face(np.stack([np.c_[[-w_ * 1.08, w_ * 1.08], [y_, y_], [.022, .022]] for w_, y_ in zip(w, y)]), (0, 0, 1)), face(np.stack([np.stack([[sx * w_ * 1.10, y_ * 1.02, z_] for z_ in (0, .024)]) for w_, y_ in zip(w, y) for sx in (1,)]), (1, 0, 0), .7), face(np.stack([np.stack([[-w_ * 1.10, y_ * 1.02, z_] for z_ in (0, .024)]) for w_, y_ in zip(w, y)]), (-1, 0, 0), .7), loft(A((0, .032, .06), (0, .034, .15), (0, .032, .20)), disc(1.0, 14), (0, 1, 0), A(.044, .048, .054))]
        V, F, C = join(parts); L.append((np.c_[V[:, 0] * c - V[:, 1] * d + s * .097, V[:, 0] * d + V[:, 1] * c + f, V[:, 2]], F, C))
    return join(L)
def scarf():          # 绕一圈，拧着的褶，两头垂在胸前
    a = np.linspace(0, 2 * np.pi, 49); q = np.linspace(0, 2 * np.pi, 19); A_, B = np.meshgrid(a, q, indexing='ij'); r = .034 * (1 + .13 * np.sin(3 * B + 4 * A_) + .07 * np.sin(5 * B - 7 * A_ + 1)) * (1 + .10 * np.cos(A_ + np.pi / 2)); R = .084 + r * np.cos(B); X = np.stack([1.04 * R * np.cos(A_), .96 * R * np.sin(A_) + .012, 1.470 + .016 * np.sin(A_) + 1.25 * r * np.sin(B)], -1); X[-1] = X[0]; X[:, -1] = X[:, 0]; V, F, C = solid(k.grid(X)); L = [(V, h.right(V, F), C)]; v = np.linspace(0, 1, 16); u = np.linspace(-1, 1, 15); V_, U_ = np.meshgrid(v, u, indexing='ij')
    for x0, dx, long, w, y0 in ((.030, .050, .33, .046, -.112), (-.020, -.022, .24, .042, -.104)): X = np.stack([x0 + dx * V_ + U_ * w * (.62 + .45 * V_), y0 - .026 * ss(0, .35, V_) - .009 * np.cos(U_ * 8 + V_ * 2) * (.5 + V_), 1.462 - long * V_ - .008 * np.cos(U_ * 5)], -1); L += [face(X, (0, -1, 0)), face(X + [0, .009, 0], (0, 1, 0), .8)]
    return join(L)


def parts():
    c, s = math.cos(-.34), math.sin(-.34); turn = lambda V: np.c_[V[:, 0] * c - V[:, 1] * s, V[:, 0] * s + V[:, 1] * c, V[:, 2]] * ss(1.44, 1.52, V[:, 2])[:, None] + V * (1 - ss(1.44, 1.52, V[:, 2]))[:, None]          # 脸转向街口
    Vh, Fh, Ch = mesh(_head, (-.10, -.135, 1.40), (.10, .125, 1.74), .0034, 3600); Vr, Fr, Cr = mesh(_hair, (-.105, -.10, 1.53), (.105, .14, 1.755), .0040, 1800); H = []
    for sd, w in ((-1, (-.246, -.038, .905)), (1, (.246, -.038, .905))): V, F, C = mesh(_hand, (-.035, -.062, -.18), (.066, .050, .045), .0032, 900); V = V @ np.array([[1, 0, 0], [0, math.cos(-.28), math.sin(-.28)], [0, -math.sin(-.28), math.cos(-.28)]]); V, F = (V * [-1, 1, 1], F[:, ::-1]) if sd > 0 else (V, F); H.append((V + A(*w) + [0, 0, .012], F, C))
    B = [solid(k.lathe([(.011, 0), (.012, .004), (.006, .007), (0, .0075)], 10)) for _ in range(5)]; bt = join([(np.c_[V[:, 0] + .035, -V[:, 2] - .010 - np.interp(-z, -A(1.36, 1.22, 1.0, .82, .66), A(.118, .134, .128, .158, .176)), z + V[:, 1]], F, C) for (V, F, C), z in zip(B, (1.10, .98, .86, .74, .62))])
    eye = [(np.c_[x0 + .0085 * np.cos(q), -.0935 + .30 * (.0085 * np.cos(q)) ** 2 * 30, 1.6225 + .0036 * np.sin(q)]) for x0 in (-.031, .031) for q in [np.arange(10) * math.pi / 5]]; fan = lambda P: (np.vstack([P.mean(0) - [0, .0008, 0], P]), np.c_[0 * np.arange(len(P)), np.arange(len(P)) + 1, (np.arange(len(P)) + 1) % len(P) + 1], tone(np.zeros((len(P) + 1, 3)))); E = [fan(P) for P in eye]; brow = [loft(A((s_ * .016, -.0955, 1.641), (s_ * .030, -.0935, 1.647), (s_ * .046, -.080, 1.643)), disc(1.0, 6), (0, 0, 1), A(.0035, .0042, .002)) for s_ in (-1, 1)]; lids = join(E + brow); Vr, Fr, Cr = join([(Vr, Fr, Cr), lids])
    return {'皮_头': (turn(Vh), Fh, Ch), '发_头': (turn(Vr), Fr, Cr), '皮_手': join(H), '衣_外套': coat(), '衣_袖': join([sleeve(-1), sleeve(1)]), '裤_裤': legs(), '靴_靴': boots(), '巾_围巾': scarf(), '铁_扣子': bt}
