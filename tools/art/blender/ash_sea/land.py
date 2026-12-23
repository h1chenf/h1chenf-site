"""壳四周的东西：灰海、灰丘、远处的灰山、近处烧焦的硬块、掉下来的壳片、弯掉的巨针、孤零零的半座门、雾里的旧城。
灰海是历代烧完的残壳落成的灰；只有当中这一只烧不完。没有风，灰直直地落，所以灰丘是一摊一摊堆出来的，不是风吹的沙丘。
用法：land.py [名字...]     不写名字全做；存 WORK/四周.npz"""
import functools, os, sys, time, numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor_stage'))
import husk, plan as p
import kit as k
from kit import M, ss, unit, curve, noise1
from skin import noise
import ash, crag
def n2(x, y, f, s, oct=4, z=0.0): return noise(np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), z), -1), f, s, oct)
def ridge(x, y, f, s, oct=4): return 1 - 2 * np.abs(n2(x, y, f, s, oct))
def grid(X, Y, Z, c=1.0): g = k.grid(np.stack([X, Y, Z], -1)); g.C = [np.broadcast_to(np.asarray(c, float), X.shape).ravel().copy()]; return g


# ---------- 地 ----------
SHORE_X = [(-60, 46), (-22, 40), (-7.7, 33.5), (-3, 29.5), (3, 26), (9, 24.9), (24, 24.6), (45, 26), (90, 34)]          # 灰海的边：在哪个 X，边在哪个 Y
def shore(x): q = np.array(SHORE_X, float); return np.interp(x, *q.T) + 1.1 * n2(x, 0 * np.asarray(x), .16, 11, 4)
def husk_r(x, y): """离壳脚那一圈有多远（米），圈里是负的。"""; i = np.argmin(abs(husk.ZS - .8)); cx, cy, a, b = husk.PROF[i]; r = np.hypot((x - cx) / a, (y - cy) / b); return (r - 1) * (a + b) / 2, np.arctan2(x - cx, -(y - cy))
def height(x, y):
    """地有多高。灰海是平的，过了边慢慢起坡，壳脚下堆得最厚。"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); d = y - shore(x); land = ss(0, 2.6, d); r, a = husk_r(x, y)
    far = np.hypot(x - 14, y - 42); body = .40 * ss(0, 7, d) + .55 * np.exp(-np.maximum(r, 0) / 5.0) * ss(0, 5, d) + .9 * np.exp(-np.maximum(r, 0) / 3.0) * ss(p.HUSK - 2, p.HUSK + 8, y); fan = ridge(a * 9, r * .22, 1, 21, 3) * np.exp(-((np.maximum(r, 0) - 4.5) / 4.5) ** 2)          # 从壳脚往外淌的一条条灰脊
    z = land * (body + .20 * fan * ss(0, 4, d) + .34 * n2(x, y, (.13, .20, 1), 22, 5) * ss(0, 5, d) + .09 * n2(x, y, .8, 23, 4))
    for cx, cy, w, h in ((9.6, 29.4, 5.4, .62), (1.5, 35, 6.0, .42), (23.5, 29, 3.4, .10), (36, 39, 7, 1.1), (17.0, 27.6, 3.4, .30), (20.8, 33.6, 2.6, .85), (4.6, 28.2, 3.6, .22)): q = np.hypot((x - cx) / w, (y - cy) / (w * .72)); z = z + land * h * np.clip(1 - q, 0, 1) ** 1.25 * (1 + .18 * ridge(np.arctan2(y - cy, x - cx) * 3, q * 1.5, 1, int(cx * 10), 3))          # 上头直直落下来的灰，一堆一堆
    if (d > 0).any(): c = ss(-.05, .32, n2(x, y, (.10, .16, 1), 91, 3) + .50 * np.exp(-((r - 2.5) / 4.5) ** 2) + .30 * ss(20, 30, x) - .5 * ss(0, -6, x)) * ss(.8, 5.5, d); wx, wy = x + .8 * n2(x, y, .4, 92, 3), y + .8 * n2(x, y, .4, 93, 3); z = z + c * (.42 * np.clip(ridge(wx, wy, (.36, .5, 1), 94, 5) - .30, 0, 1) + .26 * np.clip(ridge(wx, wy, 1.25, 95, 4) - .15, 0, 1))          # 硬脊
    lane = np.exp(-(y / 2.2) ** 2); sea = (.026 * n2(x, y, (.22, .30, 1), 24, 3) + .010 * n2(x, y, 1.1, 25, 3)) * (1 - .8 * lane)
    near = (y < -3) & (y > -40) & (np.abs(x) < 40)
    if near.any(): sea = np.array(sea, float); sea[near] = sea[near] + ash.slab(x[near][None], y[near][None])[0]
    return z + (1 - land) * sea - .03 * np.exp(-(d / .5) ** 2)
def wet(x, y): return np.where(y > 20, ss(-.2, 1.3, y - shore(x)), 0.0)          # 0 是灰海，1 是灰丘
def ground():
    """近处那一片切得细，贴图也细；岸和灰丘一片；两边和远处再往外接。每片的 C 存“是不是灰丘”。"""
    P = {}; j = lambda *a: np.unique(np.concatenate(a).round(4)); (x0, x1, y0, y1, _), (X0, X1, Y0, Y1, _) = ash.BOX['近'], ash.BOX['远']
    def lay(x, y): X, Y = np.meshgrid(x, y); Z = height(X, Y); hem = (X > X0 + .01) & (X < X1 - .01) & (Y < Y1 - .01) & (Y > y1 + .01) if len(x) < 60 or y[-1] > Y1 + 1 else np.zeros(X.shape, bool); return grid(X, Y, Z - .7 * hem, wet(X, Y))          # 外接的那几片格子粗，挨着细的那一片时边上往下折一截，不然翘起来会露出底下的黑
    inner = j(np.arange(x0, x1 + .01, .20), np.arange(-8.4, 8.41, .06), [x0, x1]); P['灰海近'] = lay(inner, j(np.arange(y0, -10.8, .15), np.arange(-10.8, -4, .06), np.arange(-4, y1 + .01, .16), [y1])); mx = j(np.arange(X0, -10, .24), np.arange(-10, 41, .13), np.arange(41, X1 + .01, .24), [X0, X1]); my = j(np.arange(Y0, 24, .30), np.arange(24, 33, .11), np.arange(33, 36, .2), np.arange(36, Y1 + .01, .30), [Y1]); P['灰海远'] = lay(mx, my)
    g = M(); far = 1500.0; e = lambda a, b, n: a + (b - a) * np.linspace(0, 1, n) ** 3; side = j(np.arange(y0, y1 + .01, 1), [y0, y1])
    for xs, ys in ((j(np.arange(X0, x0, 1), [X0, x0]), side), (j(np.arange(x1, X1, 1), [x1, X1]), side), (j(e(X0, -far, 26), [X0 + .02]), j(side, my[::5], [Y1])), (j(e(X1, far, 26), [X1 - .02]), j(side, my[::5], [Y1])), (j(e(X0, -far, 20), mx[::9], e(X1, far, 20)), j(e(Y1, far, 30), [Y1 - .02])), (j(e(X0, -far, 16), mx[::24], e(X1, far, 16)), j(e(y0, -far, 22)))): g.put(lay(xs, ys))
    u = M().add([[-60, -60, -.16], [90, -60, -.16], [90, 60, -.16], [-60, 60, -.16]], [[0, 1, 2, 3]], 0.0); g.put(u); P['灰地_边'] = g; return P          # 底下垫一张平的：几片地接缝的地方万一有头发丝那么细的缝，漏出来的也是灰


# ---------- 远处的灰山 ----------
def hills():
    def range_(x, y, prof, w, seed, amp, f=1.0):          # prof: 山脊 (X, 高)，在 y0 上；坡上是一道道往下冲的沟
        X, Y = np.meshgrid(x, y); h = np.interp(X, *np.array(prof, float).T); y0 = y.mean(); s = np.abs(Y - y0) / w; wx, wy = X + f * 7 * n2(X, Y, 1 / (22 * f), seed, 3), Y + f * 7 * n2(X, Y, 1 / (22 * f), seed + 5, 3); r = ridge(wx, wy, 1 / (17 * f), seed + 1, 6); gul = ridge(wx + (Y - y0) * .25, (Y - y0) * .22, 1 / (5.5 * f), seed + 3, 5); base = np.clip(1 - s, 0, 1) ** 1.25; Z = h * base * (1 + amp * (r - .35) + .30 * (gul - .55) * ss(0, .25, s)) + .10 * h * base * ridge(X, Y, 1 / (2.2 * f), seed + 2, 4); return grid(X, Y, np.where(s < 1, Z, -.5) - .15)
    P = {}; P['灰山'] = range_(np.linspace(-34, 150, 460), np.linspace(108, 196, 200), [(-34, 0), (-22, .6), (-8, 3.6), (6, 8.8), (16, 12.2), (30, 17), (48, 20), (62, 16.5), (71, 13.6), (78, 14.2), (84, 10), (92, 7.2), (104, 9.5), (122, 6), (150, 0)], 44, 31, .42)
    P['灰山_远'] = range_(np.linspace(-330, 330, 260), np.linspace(420, 560, 40), [(-330, 0), (-250, 9), (-226, 17), (-205, 9), (-165, 12), (-150, 15), (-128, 6), (-60, 2), (40, 3), (76, 14), (110, 6), (200, 20), (330, 0)], 70, 41, .30, 3.0); return P


# ---------- 焦渣 ----------
def rocks():
    """近处：烧结的焦渣和碎屑，压着画面底边。人脚下那条线往前 6 米以内不放大的。(图上 x, y, 半径几米, 压扁多少)"""
    q = p.rng(9); g = M(); sm = M()
    L = [(2, 762, .66, 1.0), (58, 776, .44, .80), (-22, 728, .46, 1.15), (82, 704, .20, .85), (112, 722, .15, .9), (28, 702, .11, .8), (292, 779, .33, .72), (232, 772, .15, .8), (150, 742, .12, .8), (210, 733, .10, .8), (330, 741, .13, .8), (384, 768, .15, .7), (1164, 756, .46, 1.05), (1120, 764, .20, .8), (1210, 762, .22, .8), (1262, 774, .30, .75), (1304, 766, .30, .85), (1352, 758, .34, 1.0), (1222, 709, .13, .8), (1296, 716, .10, .8), (976, 756, .17, 1.0), (944, 762, .19, .8), (1010, 772, .16, .7), (738, 746, .11, .9), (706, 748, .08, .8), (652, 742, .10, .8), (606, 774, .15, .7), (472, 748, .10, .8), (520, 776, .13, .7), (842, 776, .13, .7), (566, 742, .06, .8), (884, 738, .06, .8)]
    for i, (x, y, r, f) in enumerate(L): c = p.ground(x, y); g.put(crag.big(i + 2), k.move([c[0], c[1] + r * .4, height(c[0], c[1] + r * .4) - r * .10], s=[r, r, r * f], rz=q.uniform(0, 6)), c=q.uniform(.8, 1.2))
    X = q.uniform(-40, 1384, 5200); c = p.ground(X, 770 - 84 * q.random(5200) ** 2.1); keep = q.random(5200) < ss(-.02, .36, n2(c[:, 0], c[:, 1], (.55, .8, 1), 28, 3) + .30 * ss(730, 762, p.px(c)[:, 1])); c = c[keep][:1500]; far = np.stack([q.uniform(-14, 26, 170), q.uniform(-6.0, 21, 170)], 1); xy = np.vstack([c[:, :2], far]); z = height(*xy.T)          # 碎屑：一堆一堆的，越近越密；人走的那条线上几乎没有
    for i, ((x, y), z_) in enumerate(zip(xy, z)): r = min(np.exp(q.normal(-3.55, .75)), .13) if i < len(c) else min(np.exp(q.normal(-3.7, .5)), .06) * (.4 if abs(y) < 1.4 else 1); sm.put(crag.bit(i, r < .045), k.move([x, y, z_ - r * .05], s=[r, r, r * q.uniform(.6, 1.0)], rz=q.uniform(0, 6)), c=q.uniform(.7, 1.3))
    return {'焦块': g, '焦屑': sm}


# ---------- 掉下来的壳片 ----------
def shard(w, seed, th=.62, bend=9.5, fine=1.0):
    """一片掉下来的壳：外面白、断口和里面焦灰。返回 (外皮, 断口)。中心在原点，外皮朝 +Z。"""
    q = p.rng(seed); n = q.integers(6, 9); a = np.sort((np.arange(n) + q.uniform(-.32, .32, n)) / n * 2 * np.pi); R = w * q.uniform(.62, 1.0, n) * .5; O = np.stack([R * np.cos(a), R * np.sin(a) * .82], 1); E = k.resample(O, w * .035 / fine); d = np.arange(len(E)) / fine; m = unit(np.stack([np.roll(E, -1, 0)[:, 1] - np.roll(E, 1, 0)[:, 1], np.roll(E, 1, 0)[:, 0] - np.roll(E, -1, 0)[:, 0]], 1)); E = E + m * (w * .030 * noise1(d * .55, seed) + w * .014 * noise1(d * 1.9, seed + 3))[:, None]
    V, T = k.tri2d(E, area=(w * .055 / fine) ** 2, minang=24); s = V[T]; u, v = s[:, 1] - s[:, 0], s[:, 2] - s[:, 0]; f = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0] < 0; T = np.where(f[:, None], T[:, ::-1], T); bow = lambda V, z: np.stack([(bend + z) * np.sin(V[:, 0] / bend), V[:, 1] * (1 + z / 22), (bend + z) * np.cos(V[:, 0] / bend) - bend], 1)
    top, brk = M().add(bow(V, 0 * V[:, 0]), T), M(); B = len(E); lay = np.array([0, .10, .34, .68, 1.0]) * th; ring = []; ec = E.mean(0)
    for j, z in enumerate(lay): ins = np.array([0, .01, .05, .02, .07])[j] * w * .7; e = E - m * (ins * (1 + .8 * noise1(d * .8 + j * 9, seed + j)))[:, None]; ring.append(bow(e, np.full(B, -z)))
    W = np.array(ring); i = np.arange(len(lay) - 1)[:, None]; j = np.arange(B)[None]; j2 = (j + 1) % B; brk.add(W.reshape(-1, 3), np.stack([i * B + j, (i + 1) * B + j, (i + 1) * B + j2, i * B + j2], -1).reshape(-1, 4)); inn = bow(ec + (V - ec) * .93, np.full(len(V), -lay[-1])); brk.add(inn + np.c_[0 * V, .04 * w * noise(np.c_[V, 0 * V[:, 0]], 1.6 / w * 3, seed, 3)], T[:, ::-1]); return top, brk
def shards():
    """豁口底下最多：上头缺的那一块就在这儿。(图上 x, 落在哪个 Y, 多大, 仰、侧、转)"""
    P = {'壳片': M(), '壳片断口': M()}; q = p.rng(4); L = [(1168, 30.5, 4.6, 58, -14, 20), (1106, 28.6, 2.9, 20, 12, -30), (1040, 27.4, 2.5, 70, 25, 12), (1002, 27.0, 1.5, 15, -10, 40), (1212, 27.4, 1.7, 66, -20, 60), (1334, 29.0, 2.4, 60, 18, -20), (1352, 27.0, 1.6, 72, -12, 15), (960, 28.4, 1.3, 40, 10, 80), (812, 30.2, 2.1, 62, 16, -35), (770, 31.0, 1.4, 25, -12, 10), (741, 33.0, 1.9, 74, 10, 40), (700, 34.5, 1.2, 50, 0, 0), (598, 36.5, 1.3, 68, -20, 20), (560, 37.5, .9, 35, 14, 70), (845, 27.6, .9, 50, 10, 200), (1080, 26.6, 1.1, 30, 20, 130), (1140, 26.4, 1.0, 74, -16, 90), (1300, 26.0, .8, 25, 15, 10)]
    for i, (x, y, w, rx, ry, rz) in enumerate(L):
        c = p.at(x, p.HY, y); z = height(c[0], c[1]); a, b = shard(w, 40 + i, min(.62, .24 * w + .10)); xf = k.move([0, 0, 0], rz=np.radians(rz) * .4, rx=np.radians(rx), ry=np.radians(ry)); lo = min(xf(a.arrays()[0])[:, 2].min(), xf(b.arrays()[0])[:, 2].min()); up = z - lo - .30 * w * np.sin(np.radians(rx)) - .06 * w; f = lambda V, xf=xf, c=c, up=up: xf(V) + [c[0], c[1], up]; P['壳片'].put(a, f); P['壳片断口'].put(b, f)
    for i in range(150):                                                                       # 碎瓷渣：落在岸上和近岸的灰面上
        x = q.uniform(-9, 30) if i % 3 else q.normal(21, 3.5); y = shore(x) + abs(q.normal(0, 3.2)) - 1.6; w = min(np.exp(q.normal(-1.25, .5)), .8); a, b = shard(w, 400 + i % 12, .22 * w, 4, .32); xf = k.move([x, y, height(x, y) - .03 * w], rz=q.uniform(0, 6), rx=q.uniform(-.7, .7), ry=q.uniform(-.7, .7)); P['壳片'].put(a, xf); P['壳片断口'].put(b, xf)
    return P


# ---------- 弯掉的巨针 ----------
def needle(P, r0, r1, seed, eye='整', thread=1, n=14):
    """一根插在灰里、被烧弯的缝针。P 从根到头；头上是针眼：整（一个长圆的孔）、断（一边烧断了，剩个弯钩）。眼里还穿着半截烧硬的线。"""
    g, w = M(), M(); C = curve(np.asarray(P, float), n=64); s = np.linspace(0, 1, len(C)); T = unit(np.gradient(C, axis=0)); ax = unit(np.cross(T, [0, 1, 0])); L = np.linalg.norm(np.diff(C, axis=0), axis=1).sum(); Le = max(7.5 * r1, .11 * L); i0 = int(np.searchsorted(s, 1 - Le / L)); R = (r0 + (r1 - r0) * s ** .75) * (1 + .06 * noise1(s * 15, seed) + .04 * noise1(s * 41, seed + 1)); flat_ = ss(-.12, 0, s - s[i0]); sec = k.circle(1, n)
    g.put(k.sweep(C[:i0 + 1], sec, up=(0, -1, 0), scale=np.stack([R * (1 + .55 * flat_), R * (1 - .30 * flat_)], 1)[:i0 + 1])); o, t, x = C[i0], T[i0], ax[i0]; q = np.linspace(0, 2 * np.pi, 49)[:-1]; bend = C[-1] - o - t * ((C[-1] - o) @ t); f = lambda q: o + t * (Le * (.5 - .53 * np.cos(q)))[..., None] + x * (1.55 * r1 * np.sin(q) * (1 - .18 * np.cos(q)))[..., None] + bend * ((.5 - .5 * np.cos(q)) ** 2)[..., None]; rr = r1 * (.62 + .10 * noise1(q * 2.3, seed + 5))
    if eye == '整': g.put(k.sweep(f(q), sec, up=(0, -1, 0), scale=rr, closed=True))
    else:
        for a, b in ((0, 3.75), (5.55, 6.283)): m = np.linspace(a, b, 30); e = rr[0] * (1 - .8 * ss(.72, 1, np.linspace(0, 1, 30) if a == 0 else 1 - np.linspace(0, 1, 30))); g.put(k.sweep(f(m), sec, up=(0, -1, 0), scale=e))
    V, Q, Tt, K = g.arrays(); d = noise(V, .9 / max(r0, .2), seed, 4); c = C[np.argmin(np.linalg.norm(V[:, None] - C[None, ::4], axis=2), 1) * 4]; V = V + unit(V - c) * (d * r0 * .14)[:, None]; g.V, g.Q, g.T, g.C, g.n = [V], [Q] if len(Q) else [], [Tt] if len(Tt) else [], [K * (1 + .3 * d)], len(V); c = o + t * Le * .22
    for j in range(thread):
        a, b = L * (.20 + .10 * j), L * (.34 - .12 * j); h = lambda n_, ln, sg: np.stack([(sg * (1.6 * r1 + .035 * ln * np.sin(np.linspace(0, 1, n_) * 5 + j)) * np.linspace(0, 1, n_) ** .4), -.4 * r1 * np.linspace(0, 1, n_) ** .3, -ln * np.linspace(0, 1, n_) ** 1.15], 1); w.put(k.tube(curve(np.vstack([(c + h(7, a, -1) + [0, r1, 0])[::-1], c + [[0, -r1 * .2, r1 * .5]], c + h(7, b, 1)]), n=60), r1 * .17 * np.r_[np.linspace(.3, 1, 8), np.ones(44), np.linspace(1, .3, 8)], 6))
    return g, w
NEEDLES = {          # 图上的像素（从根到头）、在哪个 Y、根和头多粗、针眼、几根线
    '近右': ([(1296, 592), (1305, 552), (1316, 520), (1325, 490), (1331, 452), (1332, 412), (1327, 376), (1317, 338)], 58, .60, .225, '整', 3), '坡头': ([(690, 572), (684, 548), (681, 526), (677, 505), (669, 486), (661, 466)], 74, .40, .145, '断', 2),
    '左一': ([(64, 574), (77, 556), (92, 535), (104, 514), (113, 500), (123, 485)], 190, .86, .34, '断', 1), '左二': ([(103, 574), (118, 556), (131, 539), (141, 522), (150, 510), (160, 496)], 205, .82, .33, '整', 0),
    '中': ([(394, 574), (404, 560), (411, 543), (416, 526), (419, 513), (421, 500)], 165, .66, .26, '整', 0), '中远': ([(347, 568), (352, 556), (356, 544), (359, 535), (361, 528)], 300, .85, .42, '断', 0),
    '极远一': ([(21, 568), (22, 556), (24, 543), (24, 533)], 430, 1.2, .55, '整', 0), '极远二': ([(136, 568), (138, 560), (140, 552), (142, 541)], 430, 1.1, .5, '断', 0)}
def needles():
    P = {}
    for i, (n, (xy, Y, r0, r1, eye, th)) in enumerate(NEEDLES.items()): a, w = needle(p.at(*np.array(xy, float).T, Y), r0, r1, 70 + i * 3, eye, th, 16 if Y < 80 else 8); P['巨针_' + n] = a; P['针线_' + n] = w
    return {n: m for n, m in P.items() if m.n}


# ---------- 半座门、旧城 ----------
def gate(): Y = 60.0; return {'孤门': crag.gate(p.at(1206, 553, Y), (Y + p.D) / p.F)}
def zhuta(n=6000):
    """他那座螺旋烛塔，就用网站上的 zhuta.glb，减到 n 个面。高 1，立着。"""
    import fast_simplification as fs, trimesh
    m = trimesh.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), *'../../../../public/models/zhuta.glb'.split('/')), force='mesh'); V, F = fs.simplify(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.int32), 1 - n / len(m.faces)); return V[:, [0, 2, 1]] * [1, -1, 1], F
def city():
    """蜃楼：最高的是他那座螺旋烛塔，四周是熄掉的蜡烛一样的塔和屋脊。图上 (190–335, 490–560)。"""
    g = M(); q = p.rng(17); Y = 250.0; u = (Y + p.D) / p.F; O = lambda x: np.array([(x - 672) * u, Y, 0.]); V, F = zhuta(); h = 84 * u; g.add(V * h + O(258) + [0, 0, 1.0], F)
    def tower(x, w, h, tip, seed):          # 细高的塔：几节收分，顶上一截没点着的芯子
        r = p.rng(seed); w, h, tip = w * u / 2, h * u, tip * u; pr = [(w * 1.12, 0)]; z = 0
        for i in range(3): z1 = h * (i + 1) / 3; f = 1 - .10 * i; pr += [(w * f, z + .01 * h), (w * f * .95, z1 - .03 * h), (w * f * 1.10, z1 - .02 * h), (w * f * 1.10, z1)]; z = z1
        pr += [(w * .62, h + tip * .22), (w * .30, h + tip * .60), (w * .10, h + tip * .9), (.02, h + tip)]; g.put(k.lathe(pr, 8, r.uniform(0, 1)), k.move(O(x) + [0, r.uniform(-8, 8), 0]))
    for i, (x, w, hh, tip) in enumerate(((215, 7, 30, 16), (282, 6, 36, 18), (318, 5, 20, 12), (236, 5, 22, 12), (242, 4, 14, 14), (270, 4, 24, 10), (296, 4, 14, 8), (203, 3, 10, 7), (228, 6, 12, 6), (305, 4, 9, 6), (334, 3, 9, 8), (190, 3, 6, 5), (48, 5, 14, 22), (174, 4, 10, 20), (384, 3, 6, 9))): tower(x, w, hh, tip, 30 + i)
    for i in range(24): x = 262 + 32 * q.normal(); w, hh = q.uniform(4, 11) * u, q.uniform(4, 15) * u * np.exp(-((x - 262) / 58) ** 2); y = q.uniform(-10, 10); g.put(k.box((-w / 2, 0, 0), (w / 2, w * .8, hh)), k.move(O(x) + [0, y, 0])); g.add(np.array([[-w * .56, -.4, hh], [w * .56, -.4, hh], [0, w * .4, hh + w * .55], [-w * .56, w * .8, hh], [w * .56, w * .8, hh]]) + O(x) + [0, y, 0], [[0, 1, 2], [1, 4, 2], [4, 3, 2], [3, 0, 2]])
    return {'蜃楼': g}


# ---------- 余烬、往上飘的灰 ----------
def embers():
    """洞口里一小堆还没灭的，近处焦块脚下零星几粒。只是小小的亮点，不是火堆。"""
    q = p.rng(31); g = M(); bit = lambda c, r: g.put(crag.bit(q.integers(14)), k.move(c, s=r, rz=q.uniform(0, 6)))
    for i in range(130): x = 902 + 22 * q.normal(); Y = q.uniform(31.5, 36); c = p.at(x, 0, Y); bit([c[0], Y, height(c[0], Y) + .02], min(np.exp(q.normal(-2.7, .45)), .16))
    for x, y, n in ((170, 742, 9), (446, 741, 8), (640, 752, 6), (728, 746, 6), (1112, 757, 8), (1246, 764, 5)):
        for i in range(n): c = p.ground(x + 9 * q.normal(), y + 3 * q.normal()); bit([c[0], c[1], height(c[0], c[1]) + .006], min(np.exp(q.normal(-4.9, .4)), .014))
    return {'余烬': g}
def cards():
    """火舌和烟：一片片对着镜头的贴图（smoke.py 画的）。每行：底边正中在哪、多高、用第几团、浓淡、左右翻不翻、拉宽几倍、底下有几成藏在断边后头。"""
    F, S = [], []
    for i, (x, h, a) in enumerate(((908, 2.5, 1.0), (901, 1.7, .95), (917, 1.9, .95), (893, 1.0, .9), (925, .9, .9), (886, .6, .8))): c = p.at(x, 0, 32.4 + .25 * i); F.append((c[0], c[1], height(c[0], c[1]) - .06 * h, h, i % 4, a, i % 2, 1.0, 0))
    for i, (x, y, h) in enumerate(((166, 741, .24), (174, 744, .13), (447, 743, .19), (441, 744, .11), (1113, 757, .20), (1105, 758, .12), (727, 749, .10), (1247, 766, .15))): c = p.ground(x, y); F.append((c[0], c[1], height(c[0], c[1]) - .01, h, (i + 1) % 4, .95, i % 2, 1.0, 0))
    put = lambda c, h, w, a, f, k, low: S.append((c[0], c[1], c[2] - low * h, h, k, a, f, w, low))
    for i, (x, y, h, w, a) in enumerate(((1152, 154, 13, 1.5, .34), (1191, 218, 17, 1.3, .44), (1222, 284, 12, 1.5, .38), (1231, 298, 9, 1.5, .32))): put(husk.cast(x, y)[0][0], h, w, a, i % 2, i % 3, .36)          # 细的，就从阴燃的断边上起来
    for c, h, w, a, f in (((23.0, 41.5, 21.5), 17, .56, .62, 0), ((24.4, 41.8, 18.6), 19, .54, .70, 1), ((25.3, 41.0, 15.0), 15, .46, .55, 0)): put(c, h, w, a, f, 3, .50)          # 宽的，从壳肚子里冒上来；左右都别超出壳，不然从旁边看是挂在半空的
    put(p.at(906, 524, p.HUSK - 6.6), 9, 1.2, .22, 0, 1, .30)          # 洞口那堆火上头的一缕
    return {'火舌': np.array(F, float), '烟': np.array(S, float)}
def rise():
    """没有风：灰从断边上直直地往上飘，越高越稀。"""
    q = p.rng(41); fl = M(); rim = np.array(p.TOP_F[4:] + p.TOP_B[5:], float); Y = lambda: q.uniform(p.HUSK - 6, p.HUSK + 5)
    for i in range(170):
        a = rim[q.integers(len(rim))]; up = q.exponential(95) if i % 3 else q.uniform(0, 330); c = p.at(a[0] + 9 * q.normal() + up * .16 * q.normal() + 9 * np.sin(up / 60 + a[0]), a[1] - up, Y()); s = min(np.exp(q.normal(-2.55, .42)), .20); n = unit(q.normal(size=3) + [0, -1.2, 0]); e = unit(np.cross(n, [.3, .1, 1])); b = np.cross(n, e); o = np.array([[-1, -.6], [.2, -1], [1, -.1], [.5, .9], [-.7, .7]]) * (1 + .3 * q.normal(size=(5, 2))); fl.add(c + s * (o[:, :1] * e + o[:, 1:] * b * .7), [[0, 1, 2], [0, 2, 3], [0, 3, 4]], .55 + .45 * (q.random() > .35))
    for i in range(130): x, y = q.uniform(-14, 30), q.uniform(3, 34); c = np.array([x, y, abs(q.normal(0, 5)) + .3]); s = min(np.exp(q.normal(-3.6, .4)), .05); fl.add(c + s * q.normal(size=(3, 3)), [[0, 1, 2]], .8)          # 场子里也有极少几片，慢慢落
    return {'飘灰': fl}


# ---------- 顶起来的灰壳、没烧掉的针 ----------
def lean(n, yaw):
    """局部 Z 对着 n，再绕它转 yaw。"""
    n = unit(np.asarray(n, float)); e = unit(np.cross([0, 1, .01], n)); b = np.cross(n, e); c, s_ = np.cos(yaw), np.sin(yaw); return e * c + b * s_, b * c - e * s_, n
@functools.lru_cache(None)
def flake(seed):
    """一块掀起来的灰壳：几条直边的薄板，半径约 1，厚 .1 到 .2。面是平的，边上是断口，一层一层。"""
    q = p.rng(seed); n = q.integers(4, 7); a = (np.arange(n) + q.uniform(-.30, .30, n)) / n * 2 * np.pi; K = np.stack([np.cos(a), np.sin(a) * q.uniform(.6, .95)], 1) * q.uniform(.72, 1.08, (n, 1)); E = np.vstack([K[i] + (K[(i + 1) % n] - K[i]) * t + q.normal(0, .035, 2) * (t > 0) for i in range(n) for t in (0, .28, .66)]); m = len(E); th = q.uniform(.10, .20); L = [(.55, 0, 1.0), (.985, 0, 1.0), (1.0, -.05 * th, .8), (1.03, -.42 * th, .55), (.95, -.50 * th, .5), (.97, -.95 * th, .5), (.90, -th, .45)]; V, C = [[0, 0, 0]], [1.0]
    for f, z, t in L: V += [[*(e * f), z] for e in E]; C += [t] * m
    i = np.arange(m); j = (i + 1) % m; g = M().add(np.array(V), np.vstack([np.stack([1 + k_ * m + i, 1 + (k_ + 1) * m + i, 1 + (k_ + 1) * m + j, 1 + k_ * m + j], 1) for k_ in range(len(L) - 1)]), np.array(C)); g.T.append(np.stack([0 * i, 1 + i, 1 + j], 1)); return g
def crust():
    """大壳落下来，把灰海烧硬的面砸裂、顶起来：靠壳脚的一圈板子朝外斜着翘，越远越平；岸边零星几块。"""
    q = p.rng(61); g = M(); i0 = np.argmin(abs(husk.ZS - .8)); cx, cy, a, b = husk.PROF[i0]; n = 0
    for i in range(330):
        if i < 210: az = q.uniform(-2.0, 2.0); r = .25 + q.exponential(1.9); x, y = cx + (a + r) * np.sin(az), cy - (b + r) * np.cos(az); o = np.array([np.sin(az), -np.cos(az), 0]); t = np.radians(q.uniform(22, 64) * np.exp(-r / 6)); w = min(np.exp(q.normal(-.55, .42)) * (1.15 - .06 * r), 1.5)
        else: x = q.uniform(-9, 44); y = shore(x) + q.normal(.5, .9); t = np.radians(q.uniform(3, 24)); o = unit(np.array([q.normal(), q.normal() - .4, 0])); w = min(np.exp(q.normal(-.75, .4)), 1.1)
        u = p.px([x, y, .8])[0]
        if (816 < u < 968 and y < 35) or (1185 < u < 1290 and 33 < y < 58 and w > .5) or y < shore(x) - .8 or w < .16: continue
        N = np.array([0, 0, np.cos(t)]) + o * np.sin(t); e = lean(N, q.uniform(0, 6.3)); z = height(x, y) + w * np.sin(t) * .34 + .02; g.put(flake(700 + i % 16), lambda V, e=e, w=w, c=(x, y, z): k.frame(c, *e)(np.asarray(V) * [w, w, max(w, .5)]), c=q.uniform(.75, 1.2)); n += 1
    return {'灰壳板': g}
def pins():
    """瓷烧成了灰，针烧不掉：历代壳上别的针都落在这儿，歪的歪、弯的弯。"""
    q = p.rng(63); g = M()
    for i in range(84):
        x = q.normal(21, 10) if i % 4 else q.uniform(-8, 6); y = shore(x) + abs(q.normal(0, 3.6)) + .2; u = p.px([x, y, .8])[0]; L = min(np.exp(q.normal(.10, .42)), 2.6); r = .012 + .0075 * L
        if (825 < u < 962 and y < 35) or husk_r(x, y)[0] < .5: continue
        t, az = np.radians(q.uniform(8, 68)), q.uniform(0, 6.3); d = np.array([np.sin(t) * np.cos(az), np.sin(t) * np.sin(az) * .6, np.cos(t)]); s_ = np.linspace(0, 1, 6); side = unit(np.cross(d, [0, 1, 0])); o = np.array([x, y, float(height(x, y)) - .15]); P = o + np.outer(s_ * L, d) + np.outer(q.normal(0, .16) * L * s_ ** 2.2, side); e = unit(P[-1] - P[-2])
        g.put(k.tube(P, r * np.array([.55, .8, .95, 1, 1, 1]), 6), c=q.uniform(.8, 1.3))
        if i % 5 in (0, 2): h = np.linspace(-np.pi / 2, np.pi / 2, 6); g.put(k.lathe(np.stack([2.5 * r * np.cos(h), 2.5 * r * np.sin(h)], 1), 10), k.move(P[-1] + e * r * 1.6))          # 珠针
        elif i % 5 != 4: h = np.linspace(0, 2 * np.pi, 13)[:-1]; g.put(k.sweep(P[-1] + e * (4.6 * r * (1 - np.cos(h)))[:, None] + side * (2.1 * r * np.sin(h))[:, None], k.circle(1, 4), up=(0, -1, 0), scale=.62 * r, closed=True))          # 缝衣针；剩下的头断了
    return {'小针': g}


def rubble():
    """壳脚下和孤门跟前的碎碴：掉下来摔碎的，越靠壳脚越多越大。"""
    q = p.rng(51); g = M(); N = 6000; x, y = q.uniform(-9, 40, N), q.uniform(24.3, 46, N); r, _ = husk_r(x, y); d = y - shore(x); pr = .05 + .60 * np.exp(-np.abs(r) / 2.0) + .34 * ss(17, 25, x) * ss(13, 0, np.abs(y - 34)) + .25 * np.exp(-((d - .9) / .8) ** 2); w = np.minimum(np.exp(q.normal(-1.95, .62, N)), .85); X = p.px(np.stack([x, y, 0 * x + 1], -1))[:, 0]; ok = (r > -.2) & (d > -.4) & (q.random(N) < pr * ss(-.25, .25, n2(x, y, .45, 52, 3)) * 1.1) & ~((np.abs(X - 902) < 40) & (y < 34)) & ~((np.abs(X - 1254) < 22) & (y < 58) & (w > .15)); I = np.flatnonzero(ok)[:900]; z = height(x[I], y[I])
    for i, z_ in zip(I, z): a = w[i]; g.put(crag.big(i) if a > .55 else crag.bit(i), k.move([x[i], y[i], z_ - a * .1], s=[a, a, a * q.uniform(.7, 1.25)], rz=q.uniform(0, 6), rx=q.uniform(-.3, .3)), c=q.uniform(.7, 1.45))
    return {'碎碴': g}
def mist():
    """贴着地的灰雾：壳脚前头、壳后头、灰山前头各一层，对着镜头的薄片。前后隔着它才不会粘在一起。"""
    g = M()
    for i, (y, x0, x1, h, a, s_) in enumerate(((29.5, -10, 40, 5.0, .20, 1.3), (34.0, 2, 38, 8.0, .20, 2.6), (54.0, -30, 70, 12, .34, 4.0), (96.0, -80, 120, 20, .42, 6.0), (150.0, -190, 160, 26, .30, 8.0))):
        X, Z = np.meshgrid(np.linspace(x0, x1, 61), np.linspace(-.5, h, 13)); u = (X - x0) / (x1 - x0); e = k.grid(np.stack([X, 0 * X + y, Z], -1)); w = X[0] / (y + p.D) * 9; n = .62 + .55 * n2(X / (y + p.D) * 14, Z / (y + p.D) * 30, 1, 80 + i, 4); e.C = [(np.clip(n, 0, 1.2) * a * ss(0, .16, u) * ss(1, .84, u) * np.exp(-np.maximum(Z, 0) / s_) * ss(h, h * .55, Z)).ravel()]; g.put(e)
    return {'雾片': g}
ALL = dict(地=ground, 山=hills, 焦=rocks, 片=shards, 针=needles, 门=gate, 城=city, 火=embers, 灰=rise, 碴=rubble, 板=crust, 小=pins, 雾=mist)
def save(P, f): np.savez(f, **{f'{n}|{a}': b for n, m in P.items() for a, b in zip('VQTC', m.arrays())})
def load(f):
    Z = np.load(f); P = {}
    for n in dict.fromkeys(q.split('|')[0] for q in Z.files if '|' in q): g = M(); V, Q, T, K = (Z[f'{n}|{a}'] for a in 'VQTC'); g.V, g.C, g.n = [V], [K], len(V); g.Q, g.T = [Q] if len(Q) else [], [T] if len(T) else []; P[n] = g
    return P


if __name__ == '__main__':
    F = f'{p.WORK}/四周.npz'; P = load(F) if os.path.exists(F) and sys.argv[1:] else {}
    for n in sys.argv[1:] or ALL: t = time.time(); q = ALL[n](); P.update(q); print(n, {a: (m.n, sum(map(len, m.Q)) * 2 + sum(map(len, m.T))) for a, m in q.items()}, round(time.time() - t, 1), 's', flush=True)
    [P.pop(n, None) for n in ('火舌', '烟')]; save(P, F); np.savez(f'{p.WORK}/片.npz', **cards())
