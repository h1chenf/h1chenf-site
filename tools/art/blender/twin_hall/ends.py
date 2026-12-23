"""两头各一道蜡坝：外侧那堆蜡一直漫到镜头跟前，凝成一整道冻住的蜡瀑布，人走到这儿就过不去。
里边的沿顺着正中那个镜头的画框斜着让开：镜头停在正中看不见它，滑到头它才在画面一角露出来。世界坐标，右边做一份、左边镜像。

别做成一堆堆分开的圆墩子：远看是一排大象。要一整道面连着，高低起伏，蜡条一根挨一根，条和条之间垫着蜡皮、不留黑缝，脚下化开。"""
import math, numpy as np
import plan as p, kit as k, pour
from flow import Vat
from forms import Part, I4, MX
from kit import A, rng, ss, noise1
WAY = [(22.6, -3.1), (21.2, -3.75), (19.9, -3.45), (19.15, -2.3), (19.25, -.7), (20.1, 1.3), (21.6, 3.7), (23.5, 6.3), (25.9, 8.9), (28.6, 11.3), (31.4, 13.4)]      # 坝的正面从哪走到哪 (X, Y)：从背着镜头那边绕过鼻尖，再往外侧那堆蜡过去
LEDGES = [(13.8, 18.4, 1.55, .70)]     # 坝脚前头多出来的一级 (从第几米, 到第几米, 多高, 往外多少)
STUBS = [(3.7, -.66, .27, 1.05), (4.5, -.98, .19, .55), (6.6, -.78, .33, 1.75), (7.25, -.62, .19, .85), (7.7, -1.0, .24, 1.25), (10.4, -.80, .25, .95), (12.3, -.85, .36, 2.15), (13.0, -.66, .20, 1.0), (13.5, -1.05, .26, 1.5), (16.2, -.80, .30, 1.6), (16.9, -.66, .19, .8), (18.8, -.75, .27, 1.2)]      # 坝脊上烧剩的大蜡烛 (第几米, 离正面多远, 半径, 露出坝脊多高)
LIT = [(3.7, -.66, .06, .20), (6.6, -.78, .06, .22), (7.7, -1.0, .055, .18), (10.4, -.80, .055, .18), (12.3, -.85, .06, .22), (13.5, -1.05, .055, .20), (16.2, -.80, .06, .20), (18.8, -.75, .055, .18), (3.1, -.45, .075, .55), (4.15, -.50, .085, .95), (5.4, -.42, .07, .62), (5.75, -.62, .08, 1.0), (8.2, -.45, .07, .70), (8.75, -.55, .085, 1.0), (9.3, -.45, .07, .55), (11.3, -.48, .085, 1.0), (11.75, -.62, .07, .60), (14.4, -.50, .08, .85), (15.2, -.48, .07, .55), (17.4, -.5, .085, .9)]      # 点着的小蜡烛 (第几米, 离正面多远, 半径, 多长)


class Way:
    """坝的正面在地上走的那条线。s：从头走了几米；out：朝镜头、朝殿心往外几米。"""
    def __init__(w, P, step=.05):
        from scipy.interpolate import CubicSpline
        from scipy.spatial import cKDTree
        P = np.array(P, float); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = CubicSpline(q, P); X = f(np.linspace(0, q[-1], 4000)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; w.L = l[-1]; w.s = np.arange(0, w.L, step); w.P = np.stack([np.interp(w.s, l, X[:, i]) for i in (0, 1)], 1); t = np.gradient(w.P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; w.N = np.c_[-t[:, 1], t[:, 0]]; w.tree = cKDTree(w.P)
    def at(w, s, out=0.0): f = lambda a: np.interp(s, w.s, a); return f(w.P[:, 0]) + out * f(w.N[:, 0]), f(w.P[:, 1]) + out * f(w.N[:, 1])
    def find(w, X, Y): X, Y = np.broadcast_arrays(X, Y); d, i = w.tree.query(np.stack([X, Y], -1).reshape(-1, 2)); q = np.stack([X, Y], -1).reshape(-1, 2) - w.P[i]; o = np.where((q * w.N[i]).sum(1) >= 0, d, -d); return w.s[i].reshape(X.shape), o.reshape(X.shape)


def crest(s):
    """坝脊多高：鼻尖矮，往外侧那堆蜡走越来越高，一路起伏。"""
    return 1.55 + 1.35 * ss(2.5, 8.5, s) + .85 * ss(9, 17, s) + .42 * noise1(np.asarray(s) * .52, 31) + .16 * noise1(np.asarray(s) * 1.7, 32) - .9 * (1 - ss(0, 2.2, s))
def ledge(s): return max((h * ss(a, a + .9, s) * (1 - ss(b - .9, b, s)) * (1 + .22 * noise1(np.asarray(s) * .8, 41 + i)) for i, (a, b, h, _) in enumerate(LEDGES)), key=lambda q: np.max(q))


def fall(V, w, H, out, deep, s0, s1, seed, e=(.075, .13), foot=1.0):
    """一道面上的蜡瀑布：先一层蜡皮，再一层层长条。H(s)：这儿多高；out：面离线多远；deep：往里厚多少；foot：脚下往外摊多少。
    蜡皮要紧跟在蜡条后头（只差五六厘米），脚下也一样，不然条和条之间露出黑洞，又成了一排腿。"""
    prof = lambda h: [(out - .55, h + .08), (out - .10, h + .12), (out + .06, h + .02), (out + .11, h - .20), (out + .15, h * .60), (out + .15 + .09 * foot, h * .28), (out + .15 + .25 * foot, .10), (out + .15 + .67 * foot, -.01)]
    x0, y0 = np.min([w.at(np.linspace(s0, s1, 60), o) for o in (out + 1.2, out - deep - .3)], axis=(0, 2)); x1, y1 = np.max([w.at(np.linspace(s0, s1, 60), o) for o in (out + 1.2, out - deep - .3)], axis=(0, 2)); q = np.array([(.0, .10 + .50 * foot), (.07, .10 + .24 * foot), (.28, .10 + .08 * foot), (.60, .10), (1.0, .05)])
    def skin(X, Y, Z):
        s, o = w.find(X, Y); h = np.maximum(H(s), .02); u = np.clip(Z / h, 0, 1); f = out + np.interp(u, q[:, 0], q[:, 1]) + .045 * noise1(s * 2.3 + Z * .35, seed) - .02; return np.maximum(np.maximum(Z - h - .05 * noise1(s * 1.9 + o * 2.0, seed + 3), o - f), np.maximum(out - deep - o, np.maximum(s0 - s, s - s1)))
    V.slab(skin, (x0, y0, -.1), (x1, y1, float(np.max(H(np.linspace(s0, s1, 200)))) + .3), .07); g = rng(seed); m = sum(e) / 2
    for a in np.arange(s0, s1, .6):                                                          # 一截一截地挂，各按自己那儿的高矮
        h = float(H(a + .3))
        if h < .32: continue
        S = pour.Side(prof(h)); end = S.s[-1]; top = S.find(h + .04); F = []
        for j, (gap, wide, at, lo, hi) in enumerate(((2.05, 1.0, (0, .12), 1.0, 1.0), (2.1, .70, (.05, .66), .30, .75), (2.5, 1.12, (-.06, .05), .14, .60), (2.8, .52, (.0, .55), .25, .6))):
            n = .6 / (gap * m); n = int(n) + (g.random() < n % 1)
            for i in range(n): f = g.uniform(*at) * h; l = g.uniform(lo, hi) * h; F.append((a + .6 * (i + g.random()) / max(n, 1), top + f, end - top - f - g.uniform(0, .5) if j == 0 else l, g.uniform(*e) * wide, seed * 53 + int(a * 10) * 40 + j * 11 + i, .07))
        pour.feathers(V, S, lambda c, o: w.at(c, o), F, .05, .46, melt=min(.30, .16 * h))
    return V


def bank():
    """一道坝。返回 (网格, 缸, 坝脊上那几支大蜡烛)。"""
    w = Way(WAY); V = Vat((15.8, -5.6, -.12), (33.0, 15.2, 6.9), .038); V.box((0, -20, -1), (50, 40, 0)); fall(V, w, crest, 0.0, 1.5, .3, w.L - .3, 61); [fall(V, w, ledge, o, o + .2, a, b, 71 + i, (.065, .11), .6) for i, (a, b, _, o) in enumerate(LEDGES)]
    C = [(*map(float, w.at(s, o)), r, float(crest(s)) - .5, float(crest(s)) + h) for s, o, r, h in STUBS]; pour.candles(V, C, 77, foot=.10); pour.drown(V, [(x, y, r, a + .35, b) for x, y, r, a, b in C], 78, (.045, .075), face=math.radians(-150), floor=0.0, long=1.05, gap=2.4)
    return V.mesh(.22, loose=.9), V, w


def parts():
    m, V, w = bank(); top = pour._top((V.S, V.lo, V.h, V.n)); L = pour.Lot()
    for s in (1, -1):
        for i, (a, o, r, h) in enumerate(LIT): x, y = map(float, w.at(a, o)); L.small((s * x, y, top(x, y) - .10), r, h, 7000 + 50 * (s < 0) + i, i % 5 != 4)
    return {'蜡坝': Part('蜡', [(m, '蜡近')], [I4, MX]), '蜡坝烛': L.parts()}


if __name__ == '__main__':
    P = parts(); V = P['蜡坝'].meshes[0][0].arrays()[0]; print('点', len(V), '最靠里', V[np.abs(V[:, 1]) < .9, 0].min().round(2)); U = p.px(V); d = p.depth(V); print('正中镜头里露出来的点', int(((U[:, 0] < p.W) & (U[:, 1] < p.H) & (U[:, 1] > 0) & (d > 0)).sum())); E = p.px(V - [p.PAN, 0, 0]); print('滑到头时占到第几列', E[(E[:, 1] < p.H) & (E[:, 1] > 0), 0].min().round())
