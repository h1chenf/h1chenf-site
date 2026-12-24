"""一座门。一层层往里收的拱，门洞里两扇小窗，当中一股线从供台往上长、到拱顶下头分叉；外侧一根顶着蜡烛的柱；
门顶一道檐，檐上是一丛往云里长的大蜡柱；再往外还有一间暗着的矮拱。
都在门自己的坐标里做（u 往外、v 往墙里、z 往上，正面朝 -v），右边摆一份，左边镜像。蜡在 pour.py 里倒。"""
import math, numpy as np
import plan as p, kit as k, carve as c, forms as f
from forms import Part, UP, tube, rim, resample
from kit import M, A, unit, rng, ss, noise1, sweep, lathe, circle, box, curve
from plan import W0, W1, ZS, ZT, ZT1, ZL, DEEP, LEDGE, LEDGE_U, LO, PIER, VT
AT = [p.GATE, p.GATE_L]
def pair(group, *meshes): return Part(group, list(meshes), AT)
def turn(m): m.Q, m.T = [q[:, ::-1] for q in m.Q], [q[:, ::-1] for q in m.T]; return m                 # 翻个面：forms 里的平板朝墙里，这儿要朝外
def _shift(u, v): T = np.eye(4); T[:2, 3] = u, v; return T


# ---------- 拱 ----------
def bow(w, zs, zt, z0=ZL, c0=0.0, n=22, legs=9):
    """拱的线 (u, z)，从右脚过拱尖到左脚：腰身鼓、到尖上收得钝，像一朵快灭的烛焰。"""
    h = zt - zs; t = np.linspace(0, 1, n)[:, None]; P = [A(w / 2, zs), A(w / 2 * 1.01, zs + .50 * h), A(w * .24, zs + .86 * h), A(0, zt)]; R = (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]
    L = np.c_[np.full(legs, w / 2), np.linspace(z0, zs, legs)]; R = np.vstack([L[:-1], R]); return np.vstack([R, R[:-1][::-1] * [-1, 1]]) + [c0, 0]


class Open:
    """墙上开的口：照一条拱的线。给 forms.pierced 用。"""
    def __init__(s, P, c0=0.0): R = P[:(len(P) + 1) // 2]; o = np.argsort(R[:, 1], kind='stable'); s.z, s.w, s.c = R[o, 1] + np.arange(len(o)) * 1e-6, np.maximum(R[o, 0] - c0, 0), c0
    def __call__(s, z): h = np.where(z > s.z[-1], 0, np.interp(z, s.z, s.w)); return s.c - h, s.c + h


OUT, INN = bow(2 * W0, ZS, ZT), bow(2 * W1, ZS, ZT1)
def ring(d): return INN + (OUT - INN) * (d / (W0 - W1))                 # 离最里那圈 d 米的那条拱线


def splay(prof):
    """一层层往里收的拱面：prof [(离最里圈多远, 多深)...]，从外到里。"""
    return k.grid(np.stack([np.c_[Q[:, 0], np.full(len(Q), v), Q[:, 1]] for d, v in prof for Q in (ring(d),)], 1)[:, ::-1])


ROLL = [(2.43, -.02, .080), (2.03, -.16, .265), (1.63, .02, .085), (1.42, .34, .10), (.93, 1.62, .135), (.73, 1.88, .10), (.27, 3.04, .115), (.11, 3.30, .075)]       # 一道道圆棱：离最里圈多远、多深、多粗
HOLLOW = [((1.32, .50), (.99, 1.46), .20), ((.64, 2.02), (.36, 2.88), .16)]                                                  # 圆棱之间的两道凹槽，里头排一圈焰叶


def arch():
    g = M(); pr = [(2.66, 0), (2.53, 0)]
    for i, (d, v, r) in enumerate(ROLL):
        pr += [(d + r * math.cos(a), v + r * math.sin(a)) for a in np.radians(np.linspace(10, -190, 7))]
        for (d0, v0), (d1, v1), deep in HOLLOW:
            if abs(d0 - d) < .16 and v0 > v: t = np.linspace(0, 1, 6)[:, None]; q = A(d0, v0) * (1 - t) + A(d1, v1) * t; n = unit(A(v1 - v0, d0 - d1)); pr += [tuple(x) for x in q + n * deep * np.sin(t * math.pi)]
    g.put(splay(pr + [(0, 3.5), (0, DEEP + .5)]))
    for (d0, v0), (d1, v1), deep in HOLLOW:                                                          # 凹槽里往拱尖爬的焰叶
        d, v = (d0 + d1) / 2, (v0 + v1) / 2 + deep * .55; Q = ring(d); Q = Q[Q[:, 1] > ZS + .6]; P = np.c_[Q[:, 0], np.full(len(Q), v), Q[:, 1]]; w = math.hypot(d0 - d1, v0 - v1); L = c.leaf(w * .80, .80, .55, 6)
        for o, t, _ in zip(*c.spots(P, .60)): t = t * (1 if o[0] > 0 else -1); s = unit(np.cross(t, unit(A(-np.sign(o[0]) * .5, -.85, 0)))); g.put(L, k.frame(o, s, np.cross(t, s), t))
    d, v, r = ROLL[1]; Q = ring(d); Q = Q[Q[:, 1] > ZL + 1.2]; L = c.leaf(.36, .70, .42, 6); Y = A(0, 1, 0)                                                 # 宽圆棱上的焰叶，一片压一片往拱尖爬
    for o, t, _ in zip(*c.spots(np.c_[Q[:, 0], np.full(len(Q), v - r * .93), Q[:, 1]], .58)): t = t * (1 if o[0] > 0 else -1); g.put(L, k.frame(o, np.cross(Y, t), Y, t))
    for d, v, r in ROLL:                                                                             # 起拱的地方，每道圆棱一个柱头、一个座
        u = W1 + d; e = lambda f, r=r: r + (f - 1) * min(r, .14)
        for q in (-1, 1): g.put(lathe([(e(.9), -.95), (e(1.35), -.90), (e(1.35), -.80), (r, -.74), (e(1.15), -.45), (e(1.75), -.12), (e(2.05), -.06), (e(2.05), .05), (e(1.2), .12)], 12, close=True), k.move((q * u, v, ZS))); g.put(lathe([(e(2.0), 0), (e(2.0), .38), (e(1.5), .48), (e(1.7), .60), (e(1.35), .74), (r, .84)], 12, close=True), k.move((q * u, v, ZL)))
    for d, v, w, dv in ((1.16, .98, .52, .80), (.50, 2.45, .40, .66)):                                                    # 柱头这一圈连成一道带子
        for q in (-1, 1): g.put(box((q * (W1 + d) - w / 2, v - dv / 2, ZS - .30), (q * (W1 + d) + w / 2, v + dv / 2, ZS + .04), .06)); g.put(box((q * (W1 + d) - w / 2, v - dv / 2, ZL), (q * (W1 + d) + w / 2, v + dv / 2, ZL + .55), .06))
    return g


def face():
    """门两边和拱上头的墙面；拱肩里凹下去一层，塞一组大大小小的圆窗格。"""
    g = M(); u0, u1 = LEDGE_U; O = Open(ring(2.60)); g.put(turn(f.pierced(u0, u1, ZL, LEDGE - .9, O, 0, 6, 12))); E = ring(2.9)[:(len(OUT) + 1) // 2]; E = E[np.argsort(E[:, 1], kind='stable')]; half = lambda z: np.interp(z, E[:, 1], E[:, 0]); zc = LEDGE - 1.25
    for q, x1 in ((1, u1 - .55), (-1, -u0 - .15)):
        inside = lambda X, Z: (X > half(Z)) & (X < x1) & (Z < zc) & (Z > ZS + 2.2); L, B = f.nest(inside, 0, x1 + .1, ZS + 2, zc + .1, 9, .16, .07, 1.15); R = lambda V, q=q: V * [q, 1, 1]; C = resample(B[:-1], .22); g.put(M().put(rim(C if q > 0 else C, .075, -.03, 6)), R)
        for i, (x, z, r) in enumerate(L): g.put(f.rose(r, i % 2), lambda V, x=x, z=z: R(V + [x, .02, z]))
    for q in (u0 + .30, u1 - .22): g.put(f.bundle([(q, -.16, .24), (q - .27, -.04, .10), (q + .27, -.04, .10)], ZL, LEDGE - .8, None, .05)); [g.put(lathe([(.30, -.12), (.40, -.06), (.40, .06), (.30, .12)], 14, close=True), k.move((q, -.10, z))) for z in (ZS, ZL + .9, 20.6)]
    for q, u in ((1, u1), (-1, u0)): g.put(k.grid(np.stack([np.stack([np.full(7, u), np.linspace(0, 7, 7), np.full(7, z)], -1) for z in np.linspace(ZL, LEDGE, 9)], 0)[::q]))             # 两头的侧面
    return g


def pier():
    """外侧那根柱：一束细柱收在一起，柱头上插一把蜡烛；柱头往上再有一根细的顶到檐底。"""
    u, v, z = PIER; g = M(); R = [(u, v, .30)] + [(u + .33 * math.cos(a), v + .33 * math.sin(a), .13) for a in np.arange(6) * math.pi / 3 + .3]; g.put(f.bundle(R, .2, z - 1.0, None, .05)); g.put(lathe([(.42, -1.2), (.56, -1.1), (.56, -.95), (.44, -.88), (.48, -.55), (.74, -.20), (.86, -.14), (.86, 0), (.80, .06), (0, .06)], 16), k.move((u, v, z)))
    [g.put(lathe([(.42, -.14), (.55, -.07), (.55, .07), (.42, .14)], 14, close=True), k.move((u, v, q))) for q in (8.6, 12.6)]; L = c.leaf(.34, .72, .5, 6); [g.put(L, k.frame((u + .42 * math.cos(a), v + .42 * math.sin(a), z - .92), A(-math.sin(a), math.cos(a), 0), -A(math.cos(a), math.sin(a), 0), UP)) for a in np.arange(9) * 2 * math.pi / 9]
    g.put(box((u - .25, v - .1, z - .55), (u + .25, .1, z - .12), .05)); g.put(f.bundle([(u, -.55, .20), (u - .22, -.46, .10), (u + .22, -.46, .10)], z, LEDGE - .7, None, .05)); g.put(tube([(u, v + .1, z - .1), (u, v + .35, z + .9), (u, -.55, z + 2.0)], [.18, .15, .18], 8, up=(1, 0, 0))); return g


# ---------- 门洞里 ----------
def niche():
    """门洞底：墙、两扇小窗。返回 (石, 窗格, 窗里的暗)。"""
    st, br, dk = M(), M(), M(); v = DEEP; st.put(turn(f.pane(2 * W1 + 1.4, ZL - .1, ZS, ZT1 + .7, 0, v + .32, 9, 10))); W, z0, zs, zt = 1.86, ZL + .75, 12.3, 16.4
    for q in (-1, 1):
        x = q * 1.86; P = bow(W, zs, zt, z0, 0, 14, 5); S = lambda V, x=x: V + [x, 0, 0]; pr = [(.50, v + .3), (.50, v - .16), (.42, v - .24), (.30, v - .26), (.22, v - .16), (.17, v - .02), (.10, v - .06), (.02, v + .02), (0, v + .16)]; st.put(k.grid(np.stack([np.c_[Q[:, 0], np.full(len(Q), y), Q[:, 1]] for d, y in pr for Q in (f.shift(P, d),)], 1)[:, ::-1]), S); dk.put(turn(f.pane(W + .1, z0, zs, zt, 0, v + .15, 5, 8)), S)
        for u in (-.31, .31): br.put(rim(resample(k.flame(.60, 2.7, 9, (u, zs - 1.2)), .22), .045, v + .06, 5), S)
        br.put(tube([(0, v + .06, z0), (0, v + .06, zs + .6)], .05, 6, up=(1, 0, 0)), S); br.put(f.rose(.40, q), lambda V, x=x: V + [x, v + .02, zs + 2.05]); br.put(rim(resample(k.flame(1.0, 1.9, 9, (0, zs + 1.4)), .2), .04, v + .05, 5), S); st.put(box((x - W / 2 - .5, v - .42, z0 - .22), (x + W / 2 + .5, v + .3, z0), .05)); st.put(f.star(.7, 1.5, .25), k.move((x, v - .30, zt + .55)))
    st.put(f.bundle([(0, v - .10, .17), (-.20, v, .09), (.20, v, .09)], ZL, 13.0, None, .04)); st.put(lathe([(.17, -.5), (.34, -.08), (.40, 0), (.40, .1), (.1, .3)], 12), k.move((0, v - .08, 13.2))); return st, br, dk


def tree():
    """当中那股线：从供台后头拧着往上长，过了窗腰就一根根散开，分着叉贴到拱顶底下。"""
    g = M(); r = rng(12); v = DEEP - .62
    def limb(o, d, L, R, dep, j):
        n = 12; s = np.linspace(0, 1, n); w = r.uniform(.05, .11) * L; side = A(d[1], 0, -d[0]) if False else unit(np.cross(d, A(0, 1, 0))); b = r.uniform(-.5, .5); P = o + d * (L * s)[:, None] + side * (w * noise1(s * 2.6, j) * s + b * L * .30 * s ** 2)[:, None] + A(0, 1, 0) * (.35 * L * .12 * s ** 2)[:, None]; g.put(tube(P, R * (1 - .72 * s), 6 if R > .03 else 5, up=(0, 1, 0)))
        if dep:
            for i in range(3 if dep > 1 else 2):
                m = int(n * r.uniform(.40, .92)); t = unit(P[min(m + 1, n - 1)] - P[m - 1]); a = r.choice((-1, 1)) * r.uniform(.35, .75); e = unit(t * math.cos(a) + np.cross(t, A(0, 1, 0)) * math.sin(a)); limb(P[m], e, L * r.uniform(.40, .62), R * (1 - .72 * s[m]) * .8, dep - 1, j * 5 + i + 1)
    for i in range(9):                                                                                 # 九股拧着上去
        z = np.linspace(ZL + .1, 13.6 + r.uniform(-1.6, .8), 26); q = (z - z[0]) / (z[-1] - z[0]); a = 2.4 * q * math.pi + i * 2 * math.pi / 9; e = .10 + .20 * (1 - q) ** 2 + .16 * q ** 3; P = np.c_[-.35 + .35 * q + e * np.cos(a), v + .55 * e * np.sin(a), z]; R = .050 * (1 - .35 * q); g.put(tube(P, R, 6, up=(0, 1, 0))); x = P[-1, 0]; limb(P[-1], unit(P[-1] - P[-2] + A(x * .06 + r.normal(0, .03), 0, 0)), r.uniform(2.4, 4.2), .034, 2, 40 + i)
    return g


# ---------- 檐和檐上的蜡柱 ----------
def ledge():
    g = M(); u0, u1 = LEDGE_U
    for z0, z1, o in ((-1.05, -.80, .30), (-.84, -.60, .52), (-.62, -.34, .92), (-.36, 0, LO)): g.put(box((u0 - o * .35, -o, LEDGE + z0), (u1 + o * .25, 6.5, LEDGE + z1), .07, 2))
    P = np.c_[np.linspace(u0, u1, 9), np.full(9, -.62), np.full(9, LEDGE - .62)]; g.put(c.lace(P, .62, .85, .030, 1, inner=False)); return g


def shafts():
    """檐上那丛蜡柱站在哪、多粗、多高：当中的最高，进云里；越往外越矮，一支支露出尖。[(u, v, 半径, 顶)...]"""
    r = rng(21); C = np.array([.9, 3.0]); S = np.array([6.9, 2.8]); L = [(8.0, 1.0, .34, 32.5), (7.7, 1.9, .40, 36.0), (7.1, .9, .30, 38.5), (6.5, 1.3, .46, 41.0), (5.7, .55, .36, 43.5), (6.05, -.25, .42, 39.0), (4.6, .9, .44, 52.0), (3.2, .3, .34, 49.0), (1.9, .45, .42, 54.0), (.4, .2, .32, 50.0), (-.7, .5, .40, 52.5), (-2.0, .15, .30, 45.5), (-3.1, .5, .36, 47.0), (-4.3, .25, .28, 38.0), (-4.9, .9, .34, 41.0), (-5.5, 1.6, .32, 37.0)]
    for _ in range(9000):
        if len(L) > 92: break
        q = r.uniform(-1, 1, 2); e = math.hypot(*q); R = r.uniform(.22, .56) * (1.1 - .3 * e); u, v = C + q * S
        if e < .98 and v > .1 and all(math.hypot(u - a, v - b) > (R + d) * .74 for a, b, d, _ in L): L.append((u, v, R, 68 - 24 * e ** 2.2 + r.uniform(-5, 2) - (4 if v < 1 else 0)))
    return L


LEAN = A(3.4, 3.2)                                         # 往上都往这根轴靠一点，整丛才收得住
TIP = .26                                                  # 往上三十米靠过去几成
def stem(u, v, R, z1, seed, z0=LEDGE - .1):
    """一支大蜡柱：身上几道竖沟，半腰一两道凝住的蜡箍，顶上收成一片烛焰的尖。返回一圈圈的截面。"""
    r = rng(seed); n = 20; a = np.arange(n) * 2 * math.pi / n; m = int(r.integers(5, 9)); ph = r.uniform(0, 6); fl = 1.06 - .30 * np.abs(np.sin(a * m / 2 + ph)) ** 1.4; tip = R * r.uniform(4.2, 6.5); zz = np.r_[np.linspace(z0, z1 - tip, 6), z1 - tip * np.array([.86, .72, .55, .36, .18, .06, .0])]; s = (zz - z0) / (z1 - z0); w = np.r_[np.ones(6), 1.10, 1.02, .82, .56, .30, .12, .02]; w[1:5] *= r.uniform(.93, 1.05, 4); X = []
    for i, (z, q, e) in enumerate(zip(zz, s, w)): o = A(u, v) + (LEAN - A(u, v)) * TIP * ((z - z0) / 30); rr = R * e * (1 - .22 * q) * (fl * (1 - ss(5.5, 9, i)) + ss(5.5, 9, i)); sq = 1 - .45 * ss(6, 11, i); X.append(np.c_[o[0] + rr * np.cos(a), o[1] + rr * np.sin(a) * sq, np.full(n, z)])
    return np.array(X)


def tower(): return M() if False else _join([c.shell(stem(*q, 300 + i)) for i, q in enumerate(shafts())])
def _join(L): g = M(); [g.put(m) for m in L]; return g


# ---------- 供台、烛台、柱墩：小件 ----------
def altar():
    """门口那座供台：细腰的座，托着一块厚板。立在原点。"""
    g = lathe([(.62, 0), (.62, .14), (.50, .20), (.50, .30), (.30, .42), (.22, .70), (.34, .84), (.34, .94), (.20, 1.06), (.17, 1.34), (.30, 1.56), (.40, 1.62), (.40, 1.70), (0, 1.72)], 18); g.put(box((-.98, -.42, 1.70), (.98, .42, 1.86), .05, 2)); g.put(box((-.86, -.34, 1.60), (.86, .34, 1.71), .04)); L = c.leaf(.24, .40, .5, 6); [g.put(L, k.frame((.20 * math.cos(a), .20 * math.sin(a), 1.12), A(-math.sin(a), math.cos(a), 0), -A(math.cos(a), math.sin(a), 0), UP)) for a in np.arange(7) * 2 * math.pi / 7]; return g


def stand(h, r=.20):
    """高脚烛台：圆座、细杆、几个鼓，顶上一只浅盘。立在原点，盘面高 h。"""
    return lathe([(r * 2.3, 0), (r * 2.3, .10), (r * 1.8, .16), (r * 1.9, .26), (r * .9, .40), (r * .55, h * .30), (r * 1.15, h * .36), (r * 1.15, h * .40), (r * .5, h * .46), (r * .45, h * .70), (r * .95, h * .76), (r * .5, h * .82), (r * .8, h * .90), (r * 1.9, h * .955), (r * 2.15, h * .985), (r * 2.1, h), (r * 1.7, h * .985), (0, h * .97)], 16)


def urn(h):
    """带盖的瓮，立在方墩上。"""
    g = box((-.36, -.36, 0), (.36, .36, h * .16), .04); g.put(lathe([(.20, h * .16), (.30, h * .22), (.14, h * .30), (.13, h * .36), (.34, h * .50), (.42, h * .62), (.40, h * .70), (.26, h * .74), (.32, h * .77), (.24, h * .84), (.09, h * .90), (.12, h * .94), (.02, h)], 16)); return g


def obelisk(h):
    """台阶脚下的尖碑：方座、收分的身子、四坡的顶。"""
    g = box((-.42, -.42, 0), (.42, .42, .20), .04); g.put(box((-.34, -.34, .18), (.34, .34, .44), .04)); s = lambda e: k.rect(2 * e, 2 * e, e * .16, 1); g.put(f.stackup([(.30, .44), (.26, .50), (.20, h * .66), (.27, h * .68), (.29, h * .74), (.22, h * .77), (.24, h * .80), (.12, h * .93), (.015, h)], s)); return g


def outer():
    """外头那间矮拱：比门矮一截，沉在暗处，檐和门的檐接着。返回 (石, 暗)。"""
    g, dk = M(), M(); u0, u1, z1 = LEDGE_U[1], 14.6, 21.4; cc = (u0 + u1) / 2 + .2; w = 4.7; P = bow(w, 13.6, 18.9, 0, cc, 18, 7); pr = [(.62, .9), (.62, .62), (.50, .52), (.38, .56), (.30, .74), (.24, 1.0), (.14, .98), (.06, 1.1), (0, 1.5), (0, 2.6)]; g.put(k.grid(np.stack([np.c_[Q[:, 0], np.full(len(Q), v), Q[:, 1]] for d, v in pr for Q in (f.shift(P, d),)], 1)[:, ::-1])); O = Open(np.c_[f.shift(P, .6)[:, 0], f.shift(P, .6)[:, 1]], cc); g.put(turn(f.pierced(u0, u1, 0, z1, O, .8, 5, 10))); dk.put(turn(f.pane(w + .6, 0, 13.6, 19.2, cc, 2.5, 5, 10)))
    for z0, z1_, o in ((-.7, -.4, .1), (-.42, 0, -.45)): g.put(box((u0 - .2, o, z1 + z0), (u1 + .4, 6, z1 + z1_), .06))
    g.put(f.bundle([(u1 - .1, .55, .34), (u1 - .45, .66, .13), (u1 + .25, .66, .13)], 0, z1 - .4, None, .05)); g.put(k.grid(np.stack([np.stack([np.full(5, u1 + .3), np.linspace(.6, 9, 5), np.full(5, z)], -1) for z in np.linspace(0, 30, 6)], 0))); return g, dk


def spires():
    """门外侧矮拱檐上一丛黑影里的尖塔：细柱并着往上，露出几支尖。"""
    g = M(); r = rng(33)
    for i, (u, v, R, z1) in enumerate(((12.4, 2.0, .34, 29.5), (13.2, 1.6, .46, 33.5), (13.9, 2.2, .40, 37.0), (14.6, 1.6, .50, 34.5), (15.4, 2.2, .44, 38.5), (16.2, 1.7, .48, 33.0), (17.0, 2.3, .38, 35.5), (18.0, 1.8, .46, 31.5), (19.2, 2.2, .42, 34.0))): X = stem(u, v, R, z1, 700 + i, 21.0); g.put(c.shell(X + [(u - 3.4) * TIP * 0, 0, 0]))
    return g


def parts():
    st, br, dk = niche(); og, od = outer(); P = {'门拱': pair('门', (arch(), '石')), '门墙': pair('门', (face(), '石')), '门外柱': pair('门', (pier(), '石')), '门洞底': pair('门洞', (st, '石'), (br, '石'), (dk, '洞暗')), '分叉的线': pair('线', (tree(), '银')), '门檐': pair('门', (ledge(), '石')), '蜡柱丛': pair('塔', (tower(), '柱')), '外侧尖塔': pair('外拱', (spires(), '外石')), '外拱': Part('外拱', [(og, '外石'), (od, '洞暗')], [T @ q for q in (np.eye(4), _shift(6.4, .5)) for T in AT])}
    s = M(); s.put(altar(), k.move((-.7, -1.6, ZL), 1.12)); P['供台'] = pair('小件', (s, '石')); return P


if __name__ == '__main__':
    import time
    t = time.time()
    for n, q in parts().items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes], len(q.at or [0]))
    print(round(time.time() - t, 1), 's')
