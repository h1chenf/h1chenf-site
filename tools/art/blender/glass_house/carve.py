"""雕花件：柱头（一圈往外翻的百合瓣）、小柱头、柱脚、珠串、绞绳、拱背上的卷瓣、垂花。房子各处拿来用。
柱头跟树上的百合是同一种瓣：这间温室里的石头也像是开过花、又冻住的。"""
import functools, math, numpy as np
import kit as k
from plan import A
from kit import M, ss, rng, unit, curve, tube, lathe, circle, flame, sweep
from garden import cord, pillow, turn


@functools.lru_cache(None)
def leaf(L, W, lean, curl, hook, nu=18, nv=11, seed=0):
    """一片石头刻的瓣：贴着柱身往上长，到头往外翻，尖上卷进去。根在原点，朝 +x 翻，+z 往上。中间一道筋，两边两道浅沟，边上一道小棱。"""
    u = 1 - (1 - np.linspace(0, 1, nu)) ** 1.45; b = np.radians(lean + curl * u ** 2.4 + hook * ss(.66, 1, u) ** 1.3); d = np.diff(u) * L; x = np.r_[0, np.cumsum(np.sin((b[1:] + b[:-1]) / 2) * d)]; z = np.r_[0, np.cumsum(np.cos((b[1:] + b[:-1]) / 2) * d)]; w = W / 2 * (.62 + .38 * np.sin(np.minimum(u / .62, 1) * math.pi / 2)) * np.clip(1 - u ** 5, 0, 1) ** .55 + .004 * L
    v = np.sin(np.linspace(-1, 1, nv) * math.pi / 2); N = np.c_[-np.cos(b), np.sin(b)]; e = np.abs(v); fade = np.clip(1.15 - u, 0, 1)[:, None] * ss(0, .12, u)[:, None]; out = -.30 * v[None] ** 2 * w[:, None] + W * fade * (.050 * np.exp(-(v / .13) ** 2) - .040 * np.exp(-((e - .34) / .13) ** 2) + .030 * np.exp(-((e - .80) / .14) ** 2)); X = np.stack([x[:, None] - N[:, 0:1] * out, w[:, None] * v[None], z[:, None] - N[:, 1:2] * out], -1)
    n = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); t = .050 * W * (1 - .55 * u)[:, None, None]; T, B = X + n * t, X - n * t; m = M(); m.put(k.grid(T[:, ::-1])); m.put(k.grid(B, .94)); loop = lambda Q: np.concatenate([Q[:, 0], Q[-1, 1:-1], Q[::-1, -1]]); m.put(k.grid(np.stack([loop(T), loop(B)]))); return m


def capital(r, h, n=8, fine=1.0, top=1.0, sides=None):
    """柱头：一道绞绳箍，一只喇叭口，上下两圈百合瓣错开，瓣缝里夹一只小苞，顶上一块圆角的帽。r 柱身半径，h 总高；原点在底下正中。"""
    m = M(); q = h; e = np.arange(int(40 + 24 * fine)) * math.tau / int(40 + 24 * fine); m.put(cord(np.c_[r * 1.10 * np.cos(e), r * 1.10 * np.sin(e), 0 * e + .045 * q], np.full(len(e), .040 * q), 3, max(4, round(math.tau * r / (.22 * q))), .2, 7, closed=True))
    m.put(lathe([(r * .98, 0), (r * .98, .30 * q), (r * 1.06, .55 * q), (r * 1.20, .76 * q), (r * 1.38 * top, .87 * q), (r * 1.38 * top, .90 * q)], max(12, 2 * n))); nu, nv = (18, 11) if fine >= 1 else (10, 7)
    for i in range(n):
        a = math.tau * i / n; w = math.tau * r / n
        m.put(leaf(round(.52 * q, 3), round(min(w * 1.02, .42 * q), 3), 2, 70, 150, nu, nv), lambda V, a=a: k.move((0, 0, .09 * q), 1, a)(V + [r * 1.0, 0, 0])); b = a + math.pi / n
        m.put(leaf(round(.90 * q, 3), round(min(w * 1.12, .56 * q), 3), 1, 66, 165, nu, nv), lambda V, b=b: k.move((0, 0, .10 * q), 1, b)(V + [r * .97, 0, 0]))
        if fine >= 1: t = np.linspace(0, 1, 8); m.put(lathe(np.c_[np.maximum(1e-4, .050 * q * np.sin(np.pi * t ** .8) ** .8), t * .30 * q], 7), k.move((r * 1.24 * math.cos(a), r * 1.24 * math.sin(a), .60 * q)))
    s = sides or 4 * n; f = r * 1.50 * top; m.put(lathe([(r * 1.2, .875 * q), (f * .93, .885 * q), (f * .99, .905 * q), (f * .99, .925 * q), (f * .95, .940 * q), (f * 1.04, .955 * q), (f * 1.06, .968 * q), (f * 1.06, .990 * q), (f * 1.02, q), (0, q)], s, math.pi / s)); return m


def cup(r, h, n=6):
    """细柱上的小柱头：一圈瓣，一块小帽。"""
    m = M(); m.put(lathe([(r, 0), (r * 1.45, .05 * h), (r * 1.45, .13 * h), (r * 1.0, .18 * h), (r * 1.05, .55 * h), (r * 1.45, .80 * h), (r * 1.95, .86 * h), (r * 2.05, .90 * h), (r * 2.05, .97 * h), (r * 1.6, h), (0, h)], 12))
    for i in range(n): a = math.tau * (i + .5) / n; m.put(leaf(round(.86 * h, 3), round(min(math.tau * r / n * 1.25, .5 * h), 3), 1, 66, 140, 11, 7), lambda V, a=a: k.move((0, 0, .14 * h), 1, a)(V + [r * .98, 0, 0]))
    return m


def foot(r, h, sides=24, ph=0.0):
    """柱脚：上下两道圆箍，中间凹一道，底下一块墩。"""
    return lathe([(r * 1.62, 0), (r * 1.62, .30 * h), (r * 1.55, .34 * h), (r * 1.52, .36 * h), (r * 1.56, .42 * h), (r * 1.52, .52 * h), (r * 1.34, .57 * h), (r * 1.24, .64 * h), (r * 1.25, .72 * h), (r * 1.34, .76 * h), (r * 1.36, .82 * h), (r * 1.30, .89 * h), (r * 1.10, .93 * h), (r * 1.06, h), (r, h)], sides, ph)


def collar(r, h, n=0):
    """柱腰上的箍：两道细棱夹一道圆鼓，鼓上一圈小珠。"""
    m = M(); m.put(lathe([(r, -.50 * h), (r + .16 * h, -.46 * h), (r + .18 * h, -.38 * h), (r + .06 * h, -.30 * h), (r + .10 * h, -.22 * h), (r + .26 * h, -.10 * h), (r + .30 * h, 0), (r + .26 * h, .10 * h), (r + .10 * h, .22 * h), (r + .06 * h, .30 * h), (r + .18 * h, .38 * h), (r + .16 * h, .46 * h), (r, .50 * h)], max(12, n)))
    for i in range(n): a = math.tau * i / n; m.put(lathe([(0, -.085 * h), (.06 * h, -.06 * h), (.085 * h, 0), (.06 * h, .06 * h), (0, .085 * h)], 6), k.move(((r + .31 * h) * math.cos(a), (r + .31 * h) * math.sin(a), 0)))
    return m


def beads(P, r, step, ratio=1.0, sides=6):
    """沿一条折线排的珠子。"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(1, int(s[-1] / step)); q = (np.arange(n) + .5) * s[-1] / n; X = np.stack([np.interp(q, s, P[:, i]) for i in range(3)], 1); m = M(); b = lathe([(0, -r * ratio), (r * .72, -r * .70 * ratio), (r, 0), (r * .72, r * .70 * ratio), (0, r * ratio)], sides); [m.put(b, k.move(x)) for x in X]; return m


def crocket(h, seed=0):
    """拱背上翘起来的卷瓣：一片大的往外卷，底下托两片小的。原点在根，+z 朝外，往 +x 卷。"""
    m = M(); m.put(leaf(h, round(h * .46, 3), 8, 78, 170, 16, 9)); [m.put(leaf(round(h * .58, 3), round(h * .30, 3), 12, 70, 120, 11, 7), k.move((-.02 * h, 0, -.04 * h), 1, q * 1.25)) for i, q in enumerate((-1, 1))]; return m


def pendant(r, h, n=8):
    """倒垂的花：一只朝下的苞，外头一圈瓣往上翻。原点在顶上。"""
    m = M(); m.put(lathe([(r * 1.1, 0), (r * 1.1, -.06 * h), (r * .8, -.10 * h), (r * .9, -.20 * h), (r * .72, -.50 * h), (r * .30, -.80 * h), (r * .12, -.90 * h), (r * .17, -.95 * h), (0, -h)][::-1], 2 * n))
    for i in range(n): a = math.tau * i / n; m.put(leaf(round(.62 * h, 3), round(min(math.tau * r / n * 1.1, .4 * h), 3), 2, 58, 140, 14, 9), lambda V, a=a: k.move((0, 0, -.10 * h), 1, a)((V + [r * .92, 0, 0]) * [1, -1, -1]))
    return m
