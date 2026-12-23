"""门上的银枝：荆棘一样长出来、互相缠着的枝子。先给几根主枝，再让它自己往空处长：每根枝上隔一段冒一根小的，
越长越弯、梢头卷起来，碰到别的枝就短一点、再短一点，实在挤不下就不长。前后两层，后一层细、压在底下，看着才是缠在一起的。
都在门面的平面里长（x 横，z 高），长好了再鼓出门面。只长右边一半，左边镜像。单位米。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from kit import M, A, unit, rng, ss, noise1, tube, curve
from plan import YD, ZP, KZ, KR, RIM, DW, DZS, DZT
CELL = .03                                                 # 占地图一格多大


class Bed:
    """一层枝子长在哪：哪里许长、哪里已经有东西。"""
    def __init__(s, allow): s.x, s.z = np.arange(-.3, DW + .1, CELL), np.arange(ZP - .4, DZT + .1, CELL); X, Z = np.meshgrid(s.x, s.z); s.free = np.asarray(allow(X, Z), bool); s.X, s.Z = X, Z; s.stems = []
    def _box(s, o, r): i, j = int((o[0] - s.x[0]) / CELL), int((o[1] - s.z[0]) / CELL); n = int(r / CELL) + 1; a, b, c_, d = max(j - n, 0), j + n + 1, max(i - n, 0), i + n + 1; return slice(a, b), slice(c_, d)
    def ok(s, P, r, skip):
        for i, (o, w) in enumerate(zip(P, r)):
            if i < skip: continue
            b = s._box(o, w); m = np.hypot(s.X[b] - o[0], s.Z[b] - o[1]) < w
            if not m.any() or not s.free[b][m].all(): return False
        return True
    def take(s, P, r):
        for o, w in zip(P, r): b = s._box(o, w); s.free[b] &= np.hypot(s.X[b] - o[0], s.Z[b] - o[1]) >= w


def tendril(o, d, L, turn, hook, n=None):
    """一根枝：从 o 朝 d 出发，长 L。turn：匀匀弯多少（弧度），hook：到梢头再多卷多少。"""
    n = n or max(8, int(L / .055)); t = np.linspace(0, 1, n); a = math.atan2(d[1], d[0]) + turn * t + hook * t ** 2.6; T = np.c_[np.cos(a), np.sin(a)]; return np.asarray(o) + np.vstack([[0, 0], np.cumsum((T[1:] + T[:-1]) / 2, 0)]) * L / (n - 1)


def grow(bed, trunks, gens, seed, gap=.05):
    """trunks：[(点, 根粗, 梢粗)]。gens：每一代 (隔多远冒一根, 多长, 根粗, 卷多少, 斜出去多少度)。返回全部枝子 [(点, 每点多粗, 第几代)]。"""
    g = rng(seed); S = [(np.asarray(P, float), np.linspace(a, b, len(P)), 0) for P, a, b in trunks]; [bed.take(P, r + gap) for P, r, _ in S]; now = list(S)
    for n, (step, L, r0, hook, off) in enumerate(gens):
        new = []; g.shuffle(now)
        for P, r, _ in now:
            q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = unit(np.gradient(P, axis=0)); e = g.choice((-1, 1)); at = q[-1] * .06 + step * g.uniform(.3, .8)
            while at < q[-1] * .93:
                i = int(np.searchsorted(q, at)); at += step * g.uniform(.55, 1.2); e = -e
                for e_ in (e, -e):
                    a = math.radians(off * g.uniform(.7, 1.3)) * e_; t = T[i]; d = A(t[0] * math.cos(a) - t[1] * math.sin(a), t[0] * math.sin(a) + t[1] * math.cos(a)); h = -e_ * hook * g.uniform(.6, 1.25); h = h if g.random() < .72 else -h * .5; done = False
                    for f in (1, .8, .62, .47, .35):
                        l = L * f * g.uniform(.85, 1.15); Q = tendril(P[i], d, l, h * .28, h); w = np.linspace(r0, r0 * .34, len(Q)) * (.75 + .25 * f)
                        if bed.ok(Q, w + gap, 2 + int(len(Q) * min(.4, (r[i] + r0 + gap * 1.6) / l))): done = True; break
                    if done: bed.take(Q, w + gap); new.append((Q, w, n + 1)); break
        S += new; now = new
    return S


# ---------- 叶、刺 ----------
def jag(w, L, curl=.25, n=15, lift=.17):
    """一片带尖角的叶：两边各三个往前撇的尖，当中起脊。底在原点，往 z 长，正面朝 -y。"""
    t = np.linspace(0, 1, n); f = np.interp(t, [0, .08, .20, .27, .43, .50, .66, .72, .88, 1], [.10, .30, 1.0, .46, .92, .38, .66, .28, .16, 0.004]) * w / 2; sw = np.interp(t, [0, .2, .27, .43, .50, .66, .72, 1], [0, 1, .1, 1, .1, 1, .1, 0]) * L * .085; s = A(-1, -.55, -.16, 0, .16, .55, 1); e = A(0, .45, .55, 1, .55, .45, 0); y = -curl * L * t ** 2; F = np.stack([f[:, None] * s, y[:, None] - lift * w * (1 - .6 * t)[:, None] * e, L * t[:, None] + sw[:, None] * np.abs(s) ** 1.5], -1); B = np.stack([f[:, None] * A(.7, 0, -.7), np.repeat((y + .03 * w)[:, None], 3, 1), L * t[:, None] + 0 * A(1, 1, 1)], -1); return c.shell(np.concatenate([F, B], 1))
def put_leaf(g, leaf, o, d, y): d = unit(A(d[0], 0, d[1])); g.put(leaf, k.frame((o[0], y, o[1]), np.cross(d, (0, 1, 0)), (0, 1, 0), d))


def cast(S, seed, y0, rise, leaves=.5, thorns=.42, size=1.0, big=()):
    """把长好的枝子铸成银的：y0 贴着门面多近，rise 往外鼓多少。leaves：梢头长叶的机会；thorns：隔多远一根刺；big：第几根主枝要叶子大些。"""
    g, G = M(), rng(seed)
    for n, (P, r, gen) in enumerate(S):
        s = np.linspace(0, 1, len(P)); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = q[-1]; b = rise * (1 if gen == 0 else .75) * np.sin(np.pi * np.clip(s * 1.1, 0, 1)) ** .7 * (1 + .35 * noise1(q * 1.3, seed + n)); y = y0 - r * .5 - b; X = np.c_[P[:, 0], y, P[:, 1]]; w = r * (1 + .13 * noise1(q * 3.7, seed + 7 * n)) * np.interp(s, [0, .06, .93, 1], [1.25, 1, 1, .45]); g.put(tube(X, w, 7, up=(0, -1, 0))); T = unit(np.gradient(P, axis=0)); N = np.c_[-T[:, 1], T[:, 0]]
        if thorns:
            at = thorns * G.uniform(.4, 1.0); e = 1
            while at < L * .9:
                i = int(np.searchsorted(q, at)); at += thorns * G.uniform(.6, 1.5); e = -e if G.random() < .8 else e
                if r[i] > .030: l = (.10 + 1.9 * r[i]) * G.uniform(.8, 1.4) * size; d = unit(N[i] * e * 1.0 + T[i] * .75); u = np.linspace(0, 1, 5)[:, None]; Q = P[i] + d * l * u + T[i] * l * .30 * u ** 2; g.put(tube(np.c_[Q[:, 0], np.full(5, y[i]) - .02 * u[:, 0], Q[:, 1]], r[i] * .72 * (1 - u[:, 0]) ** .8 + .004, 5, up=(0, -1, 0)))
        if G.random() < leaves or n in big: l = size * (.26 + 2.6 * r[0]) * G.uniform(.85, 1.3); put_leaf(g, jag(l * .62, l, G.uniform(.10, .35)), P[-1] - T[-1] * l * .06, T[-1], y[-1])
        elif gen: g.put(c.ball(r[-1] * 2.3, 6), k.move((P[-1][0], y[-1] - r[-1], P[-1][1])))
        if gen and L > .55 and G.random() < leaves * 1.1: i = int(len(P) * G.uniform(.25, .5)); e = G.choice((-1, 1)); l = size * (.22 + 2.2 * r[0]) * G.uniform(.8, 1.2); put_leaf(g, jag(l * .58, l, .2), P[i], N[i] * e + T[i] * .9, y[i] - .01)
    return g


# ---------- 门上各处 ----------
def px(*q):
    """概念图左半边的像素 → 门面右半边的 (x, z)。"""
    P = np.array([p.on(u, v, y=YD) for u, v in q])[:, [0, 2]]; return P * [-1, 1]
S1 = px((633, 268), (616, 300), (610, 332), (597, 360), (583, 386), (567, 412), (548, 438), (531, 466), (522, 500), (520, 524))      # 门脚那一丛最外头的一根，从脖子上起
S2, S3, S4 = px((627, 306), (612, 352), (607, 396), (592, 428), (572, 456), (556, 484), (546, 524)), px((618, 372), (611, 410), (602, 446), (588, 474), (572, 524)), px((612, 420), (606, 455), (598, 490), (594, 524))
def sway(P, amp, wave, ph):
    """让主枝左右扭着走，几根才绞得到一起。两头不动。"""
    q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = unit(np.gradient(P, axis=0)); u = q / q[-1]; return P + np.c_[-T[:, 1], T[:, 0]] * (amp * np.sin(q / wave * 2 * math.pi + ph) * np.interp(u, [0, .10, .9, 1], [0, 1, 1, .6]))[:, None]
R0 = KR + RIM * 1.05


def rimmed(X, Z, g=.0): """钥匙孔连银锁边占着的地方。"""; return np.where(Z < p.NZ, X < p.slit(Z, RIM * 1.08 + g), False) | (np.hypot(X, Z - KZ) < R0 + g)
def edge(Z):
    """门洞边离中轴多远。"""
    import forms as f
    z, h = f.halfw(2 * DW, DZS, DZT); return np.where(Z < DZS, DW, np.interp(Z, z, h))


def pack(allow, most, least, gap=.04, big=1.2, d=.025):
    """在一块不规则的地方里塞圆，先大后小。返回 [(x, z, 半径)...]。"""
    from scipy.ndimage import distance_transform_edt as edt
    X, Z = np.meshgrid(np.arange(0, DW, d), np.arange(ZP - 1.2, DZT, d)); D = edt(allow(X, Z)) * d; o = []
    for _ in range(most):
        i = np.unravel_index(np.argmax(np.minimum(D, big) - .015 * (Z - ZP) * (D > least)), D.shape); r = min(D[i] - gap, big)
        if r < least: break
        o.append((X[i], Z[i], r)); D = np.minimum(D, np.hypot(X - X[i], Z - Z[i]) - r)
    return o


def scroll(o, r, a0, e, turns=1.5):
    """一圈圈往里卷的卷须：从圆边上角度 a0 处进来，转 turns 圈卷到心里。e：往哪边转。"""
    t = np.linspace(0, 1, int(40 + 50 * r)); a = a0 + e * 2 * math.pi * turns * t ** .92; q = r * (1 - .80 * t ** .80) * (1 + .07 * np.sin(2 * a + a0 * 3) * (.4 + .6 * t) - .05 * np.sin(3 * a + a0)); return np.asarray(o) + q[:, None] * np.c_[np.cos(a), np.sin(a)]


def thicket():
    """门脚往上的那一丛：外沿一根粗枝往上爬，挨着锁边越爬越瘦；枝和锁边之间塞满一圈圈往里卷的大卷须，越往上越小，
    一个挨一个地接着；卷须里外再长小卷和带尖的叶。"""
    P = sway(curve(S1, 90), .13, 3.7, .4); xo = lambda Z: np.interp(Z, P[::-1, 1], P[::-1, 0]); inn = lambda X, Z: (X < xo(Z) - .05) & ~rimmed(X, Z, .06) & (Z < S1[1, 1]) & (X < edge(Z) - .10); allow = lambda X, Z: inn(X, Z) & (Z > ZP - .3) | (X < xo(Z) + .22) & ~rimmed(X, Z, .02) & (Z > ZP - .3) & (Z < S1[1, 1]) & (X < edge(Z) - .05); T = [(P[::-1], .125, .050)]; S = []
    for i, (x, z, r) in enumerate(pack(inn, 26, .17)):
        near = [P] + [q for q, *_ in S]; d = [np.hypot(q[:, 0] - x, q[:, 1] - z) for q in near]; j = int(np.argmin([v.min() * (1 if n else .7) for n, v in enumerate(d)])); q = near[j][int(np.argmin(d[j]))]; e = 1 if i % 2 else -1; w = .036 + .050 * min(r, 1); S.append((scroll((x, z), r, math.atan2(q[1] - z, q[0] - x), e, 1.65 if r > .45 else 1.25), w, w * .34))      # 从挨得最近的那根枝上岔出来
    a = grow(Bed(allow), T + S, [(.44, .62, .034, 3.6, 52), (.30, .34, .025, 3.2, 50)], 11, .022); n = len(T + S); g = cast([(q, r, 1 if 0 < i < n else c_) for i, (q, r, c_) in enumerate(a)], 21, YD - .15, .17, .78, .46, 1.05)
    G = rng(51); Q = T[0][0]; T_ = unit(np.gradient(Q, axis=0))                                          # 外沿上往外张的刺叶：几小撮，不匀着排
    for at, n in ((.07, 2), (.17, 3), (.29, 4), (.40, 3), (.52, 4), (.63, 3), (.74, 3), (.84, 2)):
        for i in range(n):
            j = int(np.clip((at + G.normal(0, .020)) * len(Q), 0, len(Q) - 1)); out = A(T_[j][1], -T_[j][0]); d = unit(out * G.uniform(.55, 1.2) + T_[j] * G.uniform(.3, 1.1)); L = G.uniform(.5, 1.2); E = tendril(Q[j], d, L, G.uniform(-.7, .7), G.uniform(-.8, .8)); w = np.linspace(.060, .024, len(E)); g.put(cast([(E, w, 1)], 60 + i + int(at * 100), YD - .15, .12, 1.0, .26, 1.25))
    return g


def spray():
    """圆孔两侧：从锁边底下往外张开的一丛枝，一根比一根短地排到上下两头。"""
    allow = lambda X, Z: ~rimmed(X, Z, .0) & (X < edge(Z) - .35) & (np.hypot(X, Z - KZ) < R0 + 2.75); T = []; zc = KZ
    for a, L, turn in ((-52, .75, -.5), (-37, 1.25, -.7), (-22, 1.75, .5), (-7, 2.15, -.45), (9, 2.25, .5), (24, 1.85, -.5), (38, 1.35, .6), (52, .95, .6), (66, .70, .5)): a = math.radians(a); d = A(math.cos(a), math.sin(a)); T.append((tendril(A(0, zc) + d * (R0 - .10), d, L, turn, turn * .6), .080, .035))
    a = grow(Bed(allow), T, [(.52, 1.10, .056, 1.4, 44), (.42, .50, .038, 1.6, 46)], 71, .07); g = cast(a, 81, YD - .15, .22, .92, .28, 1.45)
    for a, L, h in ((101, 1.15, -2.2), (112, .95, -2.4), (123, .72, -2.4), (134, .55, -2.2)): a = math.radians(180 - a); d = A(math.cos(a), math.sin(a)); E = tendril(A(0, zc) + d * (R0 - .08), unit(d + A(0, .25)), L, 0, h); g.put(cast([(E, np.linspace(.075, .032, len(E)), 1)], 91, YD - .17, .10, 1.0, .3)); put_leaf(g, jag(L * .30, L * .62, .3), E[int(len(E) * .3)], d + A(.6 * d[1], -.6 * d[0]), YD - .20)                             # 圆顶上：往两边卷开的冠
    return g


def garland():
    """门洞边上挂着的：一根枝顺着门洞的边走，往门里垂下一撮撮带刺的；越往上越密，到腰上就稀了。"""
    z = np.r_[np.linspace(11.5, DZS, 60), np.linspace(DZS, DZT - .5, 60)[1:]]; x = edge(z) - .30; q = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]; P = np.c_[x - .10 * (1 + np.sin(q * 1.9)), z]; P = k.resample(P, .10, False); lim = lambda Z: np.interp(Z, [11, 20, 25, 28.5, 32, 35], [.42, .50, .85, 1.75, 1.75, .9]); allow = lambda X, Z: (X < edge(Z) - .06) & (X > edge(Z) - lim(Z)) & (np.hypot(X, Z - KZ) > R0 + 1.2)
    a = grow(Bed(allow), [(P, .065, .095)], [(.44, 1.55, .070, 2.2, 60), (.36, .80, .048, 2.4, 46), (.32, .42, .034, 2.4, 48)], 101, .045); return cast(a, 111, YD - .12, .14, .70, .36, 1.25)


def parts(): g = M(); [g.put(f()) for f in (thicket, spray, garland)]; return g


if __name__ == '__main__':
    import time
    for f in (thicket, spray, garland): t = time.time(); print(f.__name__, f().n, round(time.time() - t, 1), 's')
