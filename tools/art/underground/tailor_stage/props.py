"""台上别的东西：头顶的八音盒和弦轮、台沿的黑木板、左前角她的裁衣台和小油灯（全场唯一的暖光）。
用法：props.py          存 WORK/stage/件.npz"""
import math, os, sys, numpy as np
import plan as p, kit as k
sys.path.append(os.path.join(p.HERE, '..', 'wind_gallery'))
import lace
from kit import M, ss, unit, fbm, lathe, grid, move, block
from walk import rod
from tower import leaf
A = p.A; TAU = 2 * math.pi


class Kit:
    def __init__(s): s.m = {}
    def __getitem__(s, n): return s.m.setdefault(n, M())
def shut(m): V, F, _ = m.tris(); return M().add(V, k.outward(V, F))


# ---------- 八音盒：六面的长盒子斜着吊起来，前头一只弦轮 ----------
R, L, SIDES = .60, 2.0, 6          # 边心距、盒长、几面
AX = unit(A(.655, -.70, .10)); POS = A(-.72, 4.75, 8.72); UP = unit(A(0, 0, 1) - AX[2] * AX); SIDE = np.cross(UP, AX); W_ = L + .44          # 长轴朝镜头右前、略抬头；弦轮离盒尾多远
def world(V): V = np.asarray(V, float); return POS + V[..., :1] * SIDE + V[..., 1:2] * UP + V[..., 2:3] * AX          # 盒子自己的 (横, 上, 长轴) → 台上
local = lambda P: np.stack([(np.asarray(P, float) - POS) @ q for q in (SIDE, UP, AX)], -1)
RC = R / math.cos(math.pi / SIDES); HALF = R * math.tan(math.pi / SIDES); TURN = math.pi / 2 + .10          # 面朝哪几边
def onface(i):
    """第 i 面：(横, 往里, 长轴) → 盒子自己的坐标。"""
    a = TURN + TAU * (i + .5) / SIDES; n = A(math.cos(a), math.sin(a), 0); t = A(-math.sin(a), math.cos(a), 0); return lambda V: n * (R - V[..., 1:2]) + t * V[..., :1] + A(0, 0, 1) * V[..., 2:3]
def casket(K):
    g, s = K['盒木'], K['盒银']
    for i in range(SIDES):
        f = onface(i); h, b = HALF, .075; O = np.array([(-h, 0), (h, 0), (h, L), (-h, L)]); I = np.array([(-h + b, .16), (h - b, .16), (h - b, L - .16), (-h + b, L - .16)]); q = M()
        for (a, c), (a2, c2) in zip(zip(O, np.roll(O, -1, 0)), zip(I, np.roll(I, -1, 0))): q.add(np.array([(a[0], 0, a[1]), (c[0], 0, c[1]), (c2[0], 0, c2[1]), (a2[0], 0, a2[1])]), [[0, 1, 2], [0, 2, 3]]); q.add(np.array([(a2[0], 0, a2[1]), (c2[0], 0, c2[1]), (c2[0] * .93, .035, L / 2 + (c2[1] - L / 2) * .975), (a2[0] * .93, .035, L / 2 + (a2[1] - L / 2) * .975)]), [[0, 1, 2], [0, 2, 3]])
        J = np.c_[I[:, 0] * .93, np.full(4, .035), L / 2 + (I[:, 1] - L / 2) * .975]; q.add(J, [[0, 1, 2], [0, 2, 3]]); V, F, _ = q.tris(); V = f(V); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1) * [1, 1, 0]; F = np.where(((n * c).sum(1) < 0)[:, None], F[:, ::-1], F); g.put(M().add(V, F), world)
        w = lambda P, r, o=-.004, m=4, to=s: to.put(rod(world(f(np.c_[np.asarray(P)[:, 0], np.full(len(P), o), np.asarray(P)[:, 1]])), r, m)); Q = np.vstack([I, I[:1]]); [w(np.array([x, y]), .011) for x, y in zip(Q[:-1], Q[1:])]
        for t in (-1, 1):          # 面板上的卷草：两头各一团，当中一片叶
            c = L / 2 + t * .42; [w(k.spline(A((0, c + t * .30), (u * .13, c + t * .16), (u * .20, c - t * .02), (u * .06, c - t * .10), (u * .05, c + t * .02), (u * .11, c + t * .05)), 6), .008, .024) for u in (-1, 1)]; w(lace.drop((0, c + t * .34), (0, c - t * .02), .05, 0, 10), .006, .024)
        w(lace.drop((0, L / 2 + .17), (0, L / 2 - .17), .09, 0, 14), .009, .022); w(np.array([(0, L / 2 - .24), (0, L / 2 + .24)]), .006, .024)
        a = TURN + TAU * i / SIDES; c = A(math.cos(a), math.sin(a), 0) * RC; g.put(rod(world(np.array([c + [0, 0, z] for z in (0, L / 2, L)])), .042, 8)); [s.put(lathe([(.044, -.05), (.062, -.03), (.055, -.01), (.070, 0), (.055, .01), (.062, .03), (.044, .05)], 8), lambda V, c=c, z=z: world(V + c + [0, 0, z])) for z in (.36, L / 2, L - .36)]
    for z0, d in ((0, -1), (L, 1)):          # 两头的箍，六只角各一粒银头
        g.put(shut(lathe([(RC * .80, -.12), (RC * 1.10, -.10), (RC * 1.19, -.05), (RC * 1.19, .02), (RC * 1.12, .06), (RC * 1.12, .11), (RC * 1.02, .14), (RC * .80, .14)], SIDES, TURN)), lambda V: world(V * [1, 1, d] + [0, 0, z0 - d * .02])); a = TURN + TAU * np.arange(SIDES + 1) / SIDES; [s.put(rod(world(np.c_[RC * q * np.cos(a), RC * q * np.sin(a), np.full(len(a), z0 + d * z)]), .017, 5)) for q, z in ((1.20, -.03), (1.13, .07))]
        for b in a[:-1]: c = A(math.cos(b), math.sin(b), 0); s.put(lathe([(.002, -.09), (.045, -.05), (.065, 0), (.045, .05), (.03, .08), (.045, .11), (.004, .20)], 8), lambda V, c=c: world(c * (RC * 1.18) + np.cross(c, A(0, 0, 1)) * V[..., :1] + A(0, 0, 1) * V[..., 1:2] + c * V[..., 2:3] + [0, 0, z0 - d * .02]))
    g.put(shut(lathe([(.004, -.42), (.05, -.38), (.09, -.33), (.24, -.27), (.44, -.18), (RC * .93, -.09), (RC * .93, .02)], SIDES, TURN)), world); [s.put(rod(world(np.stack([k.spline(A((RC * 1.1, -.04), (.52, -.24), (.26, -.34), (.05, -.46)), 6)[:, 0] * math.cos(b), k.spline(A((RC * 1.1, -.04), (.52, -.24), (.26, -.34), (.05, -.46)), 6)[:, 0] * math.sin(b), k.spline(A((RC * 1.1, -.04), (.52, -.24), (.26, -.34), (.05, -.46)), 6)[:, 1]], -1)), .020, 5)) for b in TURN + TAU * np.arange(6) / 6]          # 尾巴上扣着的一只银网兜
    for b in TURN + TAU * np.arange(SIDES) / SIDES:          # 两头的角上各一丛翻开的银叶
        for z0, d in ((.02, 1), (L - .02, -1)):
            c, t = A(math.cos(b), math.sin(b), 0), A(-math.sin(b), math.cos(b), 0); [s.put(leaf((0, 0, 0), (u, 0, h), .13, .6, .7), lambda V, c=c, t=t, z0=z0, d=d: world(c * (RC * 1.03 - V[..., 1:2]) + t * V[..., :1] + A(0, 0, d) * V[..., 2:3] + [0, 0, z0 + d * .10])) for u, h in ((0, .24), (.13, .16), (-.13, .16))]
    a = np.linspace(0, TAU, 25); g.put(grid(world(np.stack([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], -1) for r, z in ((RC * .98, L - .02), (.42, L - .02), (.40, L - .30), (.05, L - .30))])))); g.put(rod(world(A((0, 0, L - .35), (0, 0, L + .2), (0, 0, W_ + .16))), .085, 10))          # 盒口、伸出来的轴
def wheel():
    """弦轮：原点在轴心，绕长轴转。返回 {名: 网格}，都在台上的方向，离轴心多远。"""
    K = Kit(); g, s = K['盒银'], K['盒银']; to = lambda V: world(V) - POS; a = np.linspace(0, TAU, 49); prof = [(.90, -.055), (.965, -.070), (1.0, -.045), (.985, 0), (1.0, .045), (.965, .070), (.90, .055), (.885, 0)]; X = np.stack([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], -1) for r, z in prof + prof[:1]]); g.put(shut(grid(to(X))))
    for i in range(8):
        b = TAU * i / 8 + .2; q = lambda V, b=b: to(np.stack([V[..., 0] * math.cos(b) - V[..., 1] * math.sin(b), V[..., 0] * math.sin(b) + V[..., 1] * math.cos(b), V[..., 2]], -1)); P = lambda C: np.c_[np.asarray(C), np.zeros(len(C))]
        g.put(rod(P(k.spline(A((.10, 0), (.26, .04), (.40, .0)), 6)), np.linspace(.038, .024, 13), 6), q)
        for t in (-1, 1): g.put(rod(P(k.spline(A((.40, 0), (.52, t * .10), (.70, t * .13), (.90, t * .02)), 6)), np.linspace(.024, .020, 19), 5), q); g.put(rod(P(k.spline(A((.62, t * .13), (.72, t * .23), (.84, t * .22), (.80, t * .14)), 5)), np.linspace(.016, .008, 16), 5), q)          # 每根辐条开成一朵焰，边上再打个卷
        g.put(rod(P(A((.40, 0), (.62, 0), (.76, 0))), A(.016, .014, .004), 5), q); s.put(lathe([(.030, 0), (.040, .03), (.020, .06), (.032, .085), (.004, .16)], 7), lambda V, q=q: q(np.stack([.99 + V[..., 2], V[..., 0], V[..., 1]], -1)))
    for j, (r, z, m) in enumerate(((.30, .10, 8), (.20, .17, 7))):          # 轮心一朵张开的铁花
        for i in range(m): b = TAU * (i + .5 * j) / m; s.put(leaf((0, 0, 0), (r, 0, 0), r * .62, .8, .5), lambda V, b=b, z=z: to(np.stack([(V[..., 0] + .05) * math.cos(b) - V[..., 2] * math.sin(b), (V[..., 0] + .05) * math.sin(b) + V[..., 2] * math.cos(b), z - V[..., 1]], -1)))
    s.put(lathe([(.10, -.08), (.12, -.02), (.12, .08), (.085, .12), (.10, .16), (.06, .22), (.085, .26), (.004, .32)], 12), to); return K.m
def icicle(at, h, r, seed, n=9):
    """一根蜡凌：上粗下细，当中鼓几处。"""
    z = np.linspace(0, 1, 14); w = r * ((1 - z) ** .75 * (1 + .30 * np.sin(z * 9 + seed) * (1 - z)) + .03); C = np.stack([.10 * r * np.sin(z * 7 + seed), .10 * r * np.cos(z * 5 + seed), -h * z], -1); return shut(rod(np.vstack([C[0] + [0, 0, r * .3], C, C[-1] - [0, 0, .01]]) + at, np.r_[r * .25, w, .001], n))
def pendants(K):
    """盒子底下坠着的银饰和蜡凌：位置照图上来 (列, 行, 离镜头几米, 银饰多长, 蜡多长, 粗)。"""
    s, w = K['盒银'], K['盒蜡']
    for i, (u, v, d, a, h, r) in enumerate(((621, 175, 21.0, .26, .32, .055), (637, 174, 20.9, .50, .30, .065), (688, 151, 19.6, .55, .42, .070), (727, 151, 19.0, .22, .50, .065), (757, 140, 18.7, .24, .62, .075), (672, 168, 20.2, .06, .34, .040), (650, 178, 20.6, .06, .20, .030))):
        P = p.at(u, v, d); s.put(lathe([(.004, .10), (.03, .07), (r * .8, .02), (r * 1.25, -.04 * a), (r * .7, -a * .35), (r * 1.4, -a * .55), (r * .9, -a * .75), (r * .35, -a)], 8), move(P)); [s.put(leaf((0, 0, 0), (r * 1.6, 0, .09), r * 1.2, .5, .4), lambda V, P=P, b=b, a=a: P + np.stack([V[..., 0] * math.cos(b) - V[..., 1] * math.sin(b), V[..., 0] * math.sin(b) + V[..., 1] * math.cos(b), V[..., 2] - a * .5], -1)) for b in TAU * np.arange(5) / 5]
        if i == 1: s.put(lathe([(.004, -.62), (.03, -.68), (.10, -.86), (.004, -1.16)], 4), move(P)); s.put(rod(np.array([P + [0, 0, -.45], P + [0, 0, -.65]]), .008, 4))
        w.put(icicle(P + [0, 0, -a * .96], h, r * .72, i))
    C = p.at(702, 152, 19.2); g = k.rng(11)
    for x, y, z, r, h in ((-.10, 0, .08, .13, .34), (.08, .02, .02, .15, .36), (.0, -.08, -.10, .12, .30), (.20, .0, .06, .09, .26), (-.22, .03, .02, .08, .24)): w.put(lathe([(.01, h * .62), (r * .55, h * .52), (r * .9, h * .22), (r, -h * .05), (r * .8, -h * .35), (r * .3, -h * .5)], 11), lambda V, x=x, y=y, z=z: C + [x, y, z] + V * (1 + .22 * fbm(V * 6 + x * 9, 3, 2))[..., None])
    for i, (x, y, h, r) in enumerate(((-.17, .02, 1.55, .085), (-.08, -.10, 2.65, .075), (.02, -.04, 1.10, .070), (.09, .06, 1.75, .060), (.17, -.02, 2.35, .055), (.24, .05, .85, .045), (-.24, .06, .70, .050), (.0, .10, .60, .05))): w.put(icicle(C + [x, y, -.05 + g.uniform(-.06, .06)], h, r, i * 1.7, 9))
def ropes():
    """吊着八音盒的线，和从蜡尖一直落到台面的那一根。[(两头, 粗米, 跟不跟着轮子)]。"""
    q = lambda u0, v0, d0, u1, v1, d1: np.array([p.at(u0, v0, d0), p.at(u1, v1, d1)]); r = [(q(607, 88, 21.2, 648, -60, 21.0), .012), (q(632.5, 78, 20.9, 639, -60, 20.9), .014), (q(691, 37, 19.8, 698, -60, 19.8), .012), (q(711.5, 14, 19.3, 711.5, -60, 19.3), .012), (q(715.3, 14, 19.3, 716, -60, 19.3), .012)]; Z = p.at(703.6, 250, 19.2); return r + [(np.array([Z, Z * [1, 1, 0] + [0, 0, .01]]), .008)]
def yoke(K):
    """弦轮顶上那只滑轮座、盒尾那只银钟。"""
    P = p.at(713.4, 27, 19.25); K['盒银'].put(lathe([(.05, -.12), (.10, -.06), (.07, 0), (.13, .06), (.24, .10), (.25, .14), (.10, .20), (.08, .26), (.14, .30), (.05, .36), (.03, .50)], 14), move(P)); P = p.at(632.5, 88, 20.9); K['盒银'].put(lathe([(.10, -.05), (.12, 0), (.16, .03), (.08, .10), (.04, .18), (.05, .21), (.015, .30)], 12), move(P))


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
    K = Kit(); casket(K); pendants(K); yoke(K); apron(K); table(K); return K.m, wheel(), world(A(0, 0, W_))


if __name__ == '__main__':
    os.makedirs(f'{p.WORK}/stage', exist_ok=True); o, w, at = build(); o = {f'件_{n}': m for n, m in o.items()}; o.update({f'轮_{n}': M().put(m, lambda V: V + at) for n, m in w.items()}); k.save(f'{p.WORK}/stage/件.npz', o)
