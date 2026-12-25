"""台上别的东西：台沿的黑木板、左前角她的裁衣台和小油灯（全场唯一的暖光）。八音盒在 box.py。
用法：props.py          存 WORK/stage/件.npz"""
import math, os, sys, numpy as np
import plan as p, kit as k
import lace
from kit import M, ss, unit, fbm, lathe, grid, move, block
from plan import rod
from tower import leaf
A = p.A; TAU = 2 * math.pi


class Kit:
    def __init__(s): s.m = {}
    def __getitem__(s, n): return s.m.setdefault(n, M())
def shut(m): V, F, _ = m.tris(); return M().add(V, k.outward(V, F))


# ---------- 台沿 ----------
YF = float(p.depth(p.EDGE)) - 16          # 台口的前沿
def apron(K, x0=-12.0, x1=12.0):
    g = K['台木']; X = np.arange(x0, x1 + .1, .75); prof = [(.35, .0), (-.02, .0), (-.055, -.012), (-.065, -.035), (-.055, -.058), (-.02, -.070), (.0, -.085), (.0, -.105), (.035, -.115), (.035, -.335), (.0, -.345), (-.03, -.36), (-.045, -.385), (-.03, -.41), (.0, -.425), (.03, -.445), (.06, -.46), (.06, -2.1)]; V, F, _ = grid(np.array([[(x, YF + o, z) for o, z in prof] for x in X])).tris(); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); f = (n[:, 1] < 0) | ((np.abs(n[:, 1]) < 1e-9) & (n[:, 2] > 0)); f = (n @ A(0, -1, .35)) > 0; g.add(V, np.where(f[:, None], F, F[:, ::-1])); posts = [-10.9, -7.95, -5.06, 5.06, 7.95, 10.9]
    for x in posts: g.put(block((x - .115, YF - .030, -.345), (x + .115, YF + .05, -.105), .012)); g.put(block((x - .105, YF - .022, -2.1), (x + .105, YF + .08, -.43), .012)); [g.put(rod(np.array([(x + t * .055, YF - .026, -.56), (x + t * .055, YF - .026, -2.0)]), .012, 5)) for t in (-1, 0, 1)]; [K['盒银'].put(rod(np.array([(x - t * .05, YF - .034, -.27), (x + t * .05, YF - .034, -.18)]), .006, 4)) for t in (-1, 1)]
    for a, b in zip(posts[:-1], posts[1:]):
        n = max(int(round((b - a - .3) / .98)), 1); w = (b - a - .24) / n
        for i in range(n):
            c = a + .12 + w * (i + .5); q = w * .36; P = [(c - q, -.56), (c + q, -.56), (c + q, -1.9), (c - q, -1.9), (c - q, -.56)]
            for d, r in ((0, .020), (.045, .010)): Q = [(c + (x - c) * (1 - d / q), -1.23 + (z + 1.23) * (1 - d / .67)) for x, z in P]; [g.put(rod(np.array([(u[0], YF + .052, u[1]), (v[0], YF + .052, v[1])]), r, 6)) for u, v in zip(Q[:-1], Q[1:])]
            i and g.put(block((a + .12 + w * i - .045, YF + .025, -2.1), (a + .12 + w * i + .045, YF + .09, -.46), .010))
    K['台木'].put(rod(np.array([(x, YF + .034, -.225) for x in X]), .006, 4))


# ---------- 裁衣台 ----------
TX0, TX1, TY0, TY1, TZ = -7.35, -4.50, -4.64, -3.72, -.20
LAMP = A(-6.28, -4.12, TZ)          # 小油灯在哪；火苗在它上头 .40 米
def table(K):
    g, s, br = K['桌木'], K['盒银'], K['铜']; n = 4; y = np.linspace(TY0, TY1, n + 1)
    for i in range(n): g.put(block((TX0, y[i] + .002, TZ - .070 - .002 * (i % 2)), (TX1, y[i + 1] - .002, TZ - .002 * (i % 2)), .008))
    g.put(block((TX0 - .02, TY0 - .015, TZ - .085), (TX0 + .10, TY1 + .015, TZ + .003), .012)); g.put(block((TX1 - .10, TY0 - .015, TZ - .085), (TX1 + .02, TY1 + .015, TZ + .003), .012)); g.put(block((TX0 + .15, TY0 + .05, TZ - .26), (TX1 - .15, TY0 + .09, TZ - .07), .008)); g.put(block((TX1 - .19, TY0 + .06, TZ - .26), (TX1 - .15, TY1 - .06, TZ - .07), .008))
    for x in (TX0 + .16, TX1 - .17):
        for yy in (TY0 + .11, TY1 - .11): g.put(block((x - .055, yy - .055, TZ - .28), (x + .055, yy + .055, TZ - .07), .008)); g.put(lathe([(r_, TZ - 1.6 + z) for r_, z in ((.03, 0), (.055, .04), (.04, .10), (.05, .2), (.03, .35), (.04, .7), (.055, 1.0), (.035, 1.12), (.06, 1.18), (.06, 1.24), (.04, 1.32))], 12), move((x, yy, 0)))
    m = (TX0 + TX1) / 2 - .3; [br.put(rod(np.array([(m + a, TY0 + .045, TZ - .10 + b), (m + c, TY0 + .045, TZ - .10 + d)]), .005, 4)) for a, b, c, d in ((-.36, 0, .36, 0), (.36, 0, .36, -.12), (.36, -.12, -.36, -.12), (-.36, -.12, -.36, 0))]; br.put(lathe([(.006, 0), (.018, .02), (.012, .04), (.002, .045)], 10), lambda V: np.stack([m + V[..., 0], TY0 + .05 - V[..., 2], TZ - .16 + V[..., 1]], -1))
    # 小油灯：座、肚、灯头、提手；玻璃罩另算
    br.put(lathe([(.135, 0), (.140, .008), (.130, .020), (.070, .032), (.035, .050), (.030, .075), (.055, .090), (.110, .110), (.122, .135), (.108, .160), (.060, .180), (.046, .190), (.052, .205), (.052, .222), (.040, .230)], 22), move(LAMP)); br.put(rod(LAMP + k.spline(A((-.10, 0, .16), (-.17, 0, .17), (-.19, 0, .11), (-.13, 0, .07), (-.06, 0, .085)), 6), .009, 6)); br.put(rod(LAMP + A((.05, 0, .213), (.085, -.02, .213)), .006, 5)); br.put(lathe([(.002, 0), (.017, .004), (.017, .012), (.002, .016)], 10), lambda V: LAMP + np.stack([.088 + V[..., 2], -.02 + V[..., 0], .213 + V[..., 1]], -1))
    K['灯罩'].put(lathe([(.045, .228), (.062, .275), (.070, .325), (.062, .375), (.044, .430), (.038, .500), (.042, .560)], 24), move(LAMP)); [br.put(rod(LAMP + np.stack([r * np.cos(np.linspace(0, TAU, 25)), r * np.sin(np.linspace(0, TAU, 25)), np.full(25, z)], -1), .003, 4)) for r, z in ((.042, .560), (.046, .228))]
    for i, (x, yy, r, h, lie) in enumerate(((-6.92, -4.24, .075, .15, 0), (-6.74, -3.98, .062, .13, 0), (-6.70, -4.36, .042, .085, 0), (-5.90, -4.26, .055, .19, 1), (-5.62, -3.95, .048, .10, 0))):          # 线轴
        q = (lambda V, x=x, yy=yy: V + [x, yy, TZ]) if not lie else (lambda V, x=x, yy=yy, r=r, h=h: np.stack([x + V[..., 2] - h / 2, yy + V[..., 0], TZ + r * 1.0 + V[..., 1]], -1)); g.put(shut(lathe([(.004, 0), (r, .001), (r, .012), (r * .62, .020), (r * .62, h - .020), (r, h - .012), (r, h - .001), (.004, h)], 14)), q); K['线轴'].put(lathe([(r * .60, .020), (r * .88, .030), (r * .92, h * .5), (r * .88, h - .030), (r * .60, h - .020)], 14), q)
    # 剪子：扎在台面上
    C = A(-5.10, -4.05, TZ); d = unit(A(-.16, .05, 1)); e = unit(np.cross(d, A(0, 1, 0)))
    for t in (-1, 1): s.put(rod(np.array([C + d * a + e * t * b for a, b in ((-.01, .004), (.10, .014), (.20, .008), (.28, -.012), (.36, .040))]), A(.003, .013, .015, .012, .011), 6)); a = np.linspace(0, TAU, 19); o = C + d * .43 + e * t * (.052 if t > 0 else .058); s.put(rod(o + d * (.075 * np.cos(a))[:, None] + e * (.045 * np.sin(a))[:, None], .010, 6))
    # 没裁完的一片布，从台面搭下来；散着的线头
    n, m2 = 34, 26; u = np.linspace(0, 1, m2); r = np.linspace(0, 1.55, n)[:, None]; x = -5.92 + u * .90 + .03 * np.sin(r * 4 + u * 3); over = np.maximum(r - .62, 0); f = .028 * ss(0, .5, over) * np.sin(TAU * (u * 5.2 + .5 * fbm(np.stack([u * 3 + 0 * r, r + 0 * u, 0 * r + 0 * u], -1), 4, 2))); yy = np.where(r < .62, TY0 - .012 + (.62 - r) * 1.0, TY0 - .020 - f); zz = np.where(r < .62, TZ + .012 + .004 * np.sin(u * 30 + r * 9), TZ + .008 - over + .03 * np.sin(u * 7) * ss(.5, .93, over)); K['裁片'].put(grid(np.stack([x, yy + 0 * u, zz + 0 * u], -1)[:, ::-1])); g_ = k.rng(7)
    for i in range(16): x = g_.uniform(TX0 + .1, TX1 - .15); h = g_.uniform(.18, .95); t = np.linspace(0, 1, 9); K['线头'].put(rod(np.stack([x + .025 * np.sin(t * g_.uniform(4, 9) + i) * t, np.where(t < .12, TY0 + .16 - t * 1.4, TY0 - .022 - 0 * t), np.where(t < .12, TZ + .010, TZ - (t - .12) * h)], -1), .0022, 4))


def build():
    K = Kit(); apron(K); table(K); return K.m


if __name__ == '__main__':
    os.makedirs(f'{p.WORK}/stage', exist_ok=True); k.save(f'{p.WORK}/stage/件.npz', {f'件_{n}': m for n, m in build().items()})
