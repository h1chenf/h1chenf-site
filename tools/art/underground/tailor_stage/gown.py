"""裙C：真布的裙子。一圈圈椭圆叠起来的人台，腰上一层层挂着布：里头一层灰紫的，外头两层米白的，撕成一片片尖的，腰前兜着一块坠出弧褶的，底下拖着几条长碎布。转起来自己甩开，停下来自己荡回去。
坐标和台上一样；绕着脖子顶那根吊线转，角度 0 正对镜头。
用法：gown.py [几厘米一个点]     存 WORK/cloth/裙C.npz"""
import math, os, sys, time, numpy as np
import plan as p, cloth, dress
from kit import ss, fbm, unit
A = p.A; NAME = 'C'; Q = dress.SPEC[NAME]; FPS, EVERY = 60, 6; FAR = Q['far']; M = FAR / p.F          # 图上一个像素几米
Z = lambda v: p.TALL + (p.HORIZON - np.asarray(v, float)) * M          # 图上第几行 → 离地几米
HIP = .17          # 裙摆挂在腰底下多少米，再往上由兜着的布裹着
AXIS = p.at((Q['trunk'][0][1] + Q['trunk'][0][2]) / 2, Q['trunk'][0][0], FAR); WAIST = float(Z(Q['waist']))


# ---------- 人台 ----------
def trunk():
    """身子一圈圈：[z, 往右偏, 往里偏, 横半径, 纵半径]，从低到高。腰以下是布底下的胯，图上看不见，照人台补的。"""
    T = A(*Q['trunk']); v = T[:, 0]; w = (T[:, 2] - T[:, 1]) / 2 * M; c = ((T[:, 1] + T[:, 2]) / 2 - p.W / 2) * M - AXIS[0]; k = np.interp(v, [v[0], Q['neck'], Q['neck'] + 5, Q['chest'], Q['waist']], [.95, .72, .52, .66, .78]); up = np.stack([Z(v), c, 0 * v, w, k * w], 1)[v <= Q['waist'] + .1]
    hip = A((WAIST - .10, 0, .005, .170, .135), (WAIST - .25, 0, .010, .205, .165), (WAIST - .42, 0, .010, .215, .180), (WAIST - .62, 0, .010, .205, .175), (WAIST - .78, 0, .010, .160, .140), (WAIST - .86, 0, .010, .06, .05)); B = np.vstack([up, hip]); return B[np.argsort(B[:, 0])]
def ring(phi, grow=0.0, z=WAIST):
    """身子在 z 那么高的一圈上，朝 phi 那边、离身子 grow 米的地方（相对轴心）。"""
    B = trunk(); cx, cy, a, b = (np.interp(z, B[:, 0], B[:, i]) for i in (1, 2, 3, 4)); return np.stack([cx + (a + grow) * np.sin(phi), cy - (b + grow) * np.cos(phi), np.broadcast_to(z, np.shape(phi))], -1)


def bust():
    """人台的上身，画出来的那一层：比 trunk 细，胸是鼓的。返回 (点（相对轴心）, 面)。"""
    B = trunk(); z = np.r_[np.linspace(WAIST - .30, WAIST, 8)[:-1], np.linspace(WAIST, B[-1, 0], 44)]; phi = np.linspace(-math.pi, math.pi, 57)[:-1]; from scipy.interpolate import PchipInterpolator as Pc
    q = Pc(B[:, 0], B[:, 1:])(z); V = np.stack([q[:, :1] + q[:, 2:3] * np.sin(phi), q[:, 1:2] - q[:, 3:] * np.cos(phi), np.broadcast_to(z[:, None], (len(z), len(phi)))], -1)
    for u, v, r, h in Q['bust']: x = (u - p.W / 2) * M - AXIS[0]; d = np.hypot((V[..., 0] - x) * 1.12, (V[..., 2] - Z(v)) * np.where(V[..., 2] > Z(v), .72, 1.55)) / (r * M); V[..., 1] -= np.where(V[..., 1] < q[:, 1:2], 1.25 * h * np.exp(-d ** 2.4), 0)          # 上头缓，底下收得陡
    n, m = V.shape[:2]; r, c = np.mgrid[:n - 1, :m]; k = (c + 1) % m; a, b, d, e = (x.ravel() for x in (r * m + c, r * m + k, (r + 1) * m + c, (r + 1) * m + k)); F = np.vstack([np.c_[a, b, d], np.c_[b, e, d]]); top = V[-1].mean(0) + [0, 0, .012]; V = np.vstack([V.reshape(-1, 3), V[-1] * [1, 1, 0] + (top * [1, 1, 0] - V[-1] * [1, 1, 0]) * .25 + [0, 0, z[-1] + .010], top[None]]); i = np.arange(m); j = (i + 1) % m; o = (n - 1) * m; F = np.vstack([F, np.c_[o + i, o + j, o + m + i], np.c_[o + j, o + m + j, o + m + i], np.c_[o + m + i, o + m + j, np.full(m, n * m + m)]]); return V, F


def cord(P, r, sides=6):
    """一根圆的细绳、铁丝。返回 (点, 面)。"""
    P = A(*P) if isinstance(P, list) else P; T = unit(np.gradient(P, axis=0)); a = unit(np.cross(T, A(.03, 1, .11))); b = np.cross(T, a); h = np.linspace(0, 2 * math.pi, sides + 1)[:-1]; V = P[:, None] + r * (np.cos(h)[None, :, None] * a[:, None] + np.sin(h)[None, :, None] * b[:, None]); n, m = V.shape[:2]; i, j = np.mgrid[:n - 1, :m]; k = (j + 1) % m; q = lambda x, y: (x * m + y).ravel(); return V.reshape(-1, 3), np.vstack([np.c_[q(i, j), q(i, k), q(i + 1, j)], np.c_[q(i, k), q(i + 1, k), q(i + 1, j)]])
def knob(at, r):
    """一个鼓包：肩头、胳膊肘上的珠子。"""
    e, h = np.meshgrid(np.linspace(-math.pi / 2, math.pi / 2, 11), np.linspace(0, 2 * math.pi, 17)[:-1], indexing='ij'); V = A(*at) + np.stack([np.cos(e) * np.cos(h), np.cos(e) * np.sin(h), np.sin(e)], -1) * r; n, m = e.shape; i, j = np.mgrid[:n - 1, :m]; k = (j + 1) % m; q = lambda x, y: (x * m + y).ravel(); return V.reshape(-1, 3), np.vstack([np.c_[q(i, j), q(i, k), q(i + 1, j)], np.c_[q(i, k), q(i + 1, k), q(i + 1, j)]])
def trim():
    """人台和它身上的零碎，照图一样样摆：[(点（相对轴心）, 面, 什么颜色)…]。"""
    import light; V, F = bust(); S = light.scene([(V, F)])[0]; X = lambda u: (np.asarray(u, float) - p.W / 2) * M - AXIS[0]; o = [(V, F, '身')]
    def on(P, back=False, off=.007):          # 图上的折线贴到身上去：从镜头照着图上那一点打过去，碰到身子哪儿就贴在哪儿；back：贴背后
        P = A(*P); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; q = np.linspace(0, t[-1], 30); u, v = np.interp(q, t, P[:, 0]), np.interp(q, t, P[:, 1]); z = Z(v); B = trunk(); cx, a = np.interp(z, B[:, 0], B[:, 1]), np.interp(z, B[:, 0], B[:, 3]); x = cx + np.clip(X(u) - cx, -.93 * a, .93 * a); from scipy.ndimage import gaussian_filter1d as g1
        if back: O, D = np.stack([x, 0 * x + 2, z], 1), np.broadcast_to(A(0, -1, 0), (30, 3))
        else: E = np.stack([x, 0 * x, z], 1); O = np.broadcast_to(p.CAM - A(AXIS[0], AXIS[1], 0), (30, 3)); D = unit(E - O)
        h = S.run(O.astype(np.float32), D.astype(np.float32), output=1); d = np.where(h['primID'] >= 0, h['tfar'], np.median(h['tfar'][h['primID'] >= 0])) - off; return O + D * g1(d, .8)[:, None]
    phi = np.linspace(0, 2 * math.pi, 41); o.append((*cord(np.vstack([ring(q, .001, Z(331.3)) for q in phi]), .007), '黑'))
    for q in ([(756.8, 338.6), (762, 341.6), (767.5, 345.6), (771.5, 348.2), (773.2, 349.9)], [(776.6, 338.6), (776.2, 342), (775.6, 346), (773.2, 349.9)], [(778.6, 339.6), (780.2, 344), (780.6, 348), (779.4, 353)]): o.append((*cord(on(q), .0036), '黑'))
    o.append((*cord(on([(758.2, 344.0), (756.3, 347.5), (756.6, 351), (759.0, 357), (760.2, 361.5)]), .0036), '亮')); o.append((*cord(on([(768.4, 340), (768.4, 367)], True), .0040), '黑'))
    for v in range(346, 366, 5): o += [(*cord(on([(766.2, v), (770.6, v + 5)], True, .005), .0034), '亮'), (*cord(on([(770.6, v), (766.2, v + 5)], True, .005), .0034), '亮')]
    for at, r in (((754.3, 343.8), A(3.0, 3.9, 4.6)), ((780.8, 344.0), A(2.7, 3.7, 4.4))): o.append((*knob((X(at[0]), .01, Z(at[1])), r * M), '肩'))
    for q, bead in (([(751.6, 347), (750.0, 355), (748.4, 364.5), (747.3, 380), (747.0, 393)], 2), ([(782.0, 348), (783.0, 357), (784.3, 368), (784.8, 382), (785.3, 390)], 2)):
        P = np.array([(X(u), -.02 - .03 * i, Z(v)) for i, (u, v) in enumerate(q)]); t = np.linspace(0, len(q) - 1, 40); o.append((*cord(np.stack([np.interp(t, range(len(q)), P[:, i]) for i in range(3)], 1), .0085), '亮')); o.append((*knob(P[bead], .017), '亮')); o.append((*knob(P[-1], .013), '黑'))
    return o


# ---------- 撕成什么样 ----------
def torn(s, t, wide, pieces, seed, rough=.03):
    """每个点离撕口多远（米，负的是撕掉了）。s 绕了几成，t 离腰几米，wide 这一行一圈多长；pieces：[(左边, 右边, 左边从几米开始裂, 右边从几米开始裂, 尖在几成, 尖到几米)…]。"""
    d = np.full(s.shape, -9.0); n = lambda f, q: fbm(np.stack([s * wide * f, t * f * .8, 0 * s + q], -1), seed + q, 3)
    jag = rough * (2.2 * n(4.0, 0) + 1.2 * n(11.0, 3)) + .5 * rough * np.abs(n(23.0, 5)) * 3
    for i, (a, b, qa, qb, tip, end) in enumerate(pieces):
        x = (s - a) % 1.0; w = (b - a) % 1.0 or 1.0; tip = tip * w; u = lambda q: np.clip((t - q) / (end - q), 0, 1) ** 1.35; L = np.where(t > qa, (x - tip * u(qa)) * wide, 9.0); R = np.where(t > qb, (w - (w - tip) * u(qb) - x) * wide, 9.0); e = np.minimum(np.minimum(L, R) * .93, (end - t) * .5); e = np.where(x < w, e, -9.0); d = np.maximum(d, e)
    return np.where(d > 8, 1.0, d + jag * ss(.2, .9, t))


class Layer:
    """一层布：格子、每个点离撕口多远、什么颜色、钉着的点相对身子在哪、往捏好的样子收回几成。"""
    def __init__(s, name, panel, away, dye, pin, at, hug=0.0): s.name, s.panel, s.away, s.dye, s.pin, s.at, s.hug = name, panel, away, dye, pin, at, np.broadcast_to(hug, away.shape); H = panel.home; w = np.linalg.norm(np.diff(H, axis=1), axis=2).mean(); d = np.linalg.norm(np.diff(H, axis=0), axis=2).mean(); r, c = np.mgrid[:H.shape[0], :H.shape[1]]; s.on = np.stack([r * d, c * w] if name.endswith('兜') else [c * w, r * d], -1)          # 细褶顺着布垂的方向；兜着的那块顺着弧褶
def skirt(name, full, flare, long, m, grow, pieces, dye, seed, step=.04, rough=.03, bend=1.2e-4, pleats=24):
    """一层裙摆：一块扇形卷成的筒，腰上抽着褶。full：布比腰长几倍；flare：扇形张开几弧度，越大下摆越宽。"""
    B = trunk(); a, b = (np.interp(WAIST - HIP, B[:, 0], B[:, i]) + grow for i in (3, 4)); C = 2 * math.pi * math.sqrt((a * a + b * b) / 2) * full; r0 = C / flare; k = flare / (2 * math.pi); n = int(long / step) + 1; t = np.arange(n)[:, None] * step; phi = 2 * math.pi * (np.arange(m)[None] + .5) / m + math.pi; R = (r0 + t) * k; home = np.stack([R * np.sin(phi), -R * np.cos(phi), np.broadcast_to(-(r0 + t) * math.sqrt(1 - k * k), (n, m))], -1)
    from curtain import fold
    f, x, y = fold(full); u = (np.arange(m) + .5) / m * pleats; j = np.floor(u); u = u - j; amp = np.random.default_rng(seed).uniform(.6, 1.3, pleats)[j.astype(int)]; phi0 = 2 * math.pi * (j + np.interp(u, f, x)) / pleats + math.pi; out = np.interp(u, f, y) * 2 * math.pi * a / pleats * amp * .7; top = ring(phi0, grow, WAIST - HIP) + np.stack([out * np.sin(phi0), -out * np.cos(phi0), 0 * out], -1)
    X = top[None] + np.stack([t * k * np.sin(phi0), -t * k * np.cos(phi0), np.broadcast_to(-t * math.sqrt(1 - k * k), (n, m))], -1); s_ = np.broadcast_to((phi / (2 * math.pi)) % 1, (n, m)); T = np.broadcast_to(t, (n, m)); d = torn(s_, T + HIP, (r0 + T) * flare, pieces, seed, rough); hole = d < -1.5 * step; hole[:2] = False; return Layer(name, cloth.Panel(X + [AXIS[0], AXIS[1], 0], home=home, wrap=True, hole=hole, bend=bend), d, dye, np.arange(m), top)
def strip(name, at, wide, long, dye, seed, step=.03, tip=.5, curl=0.0):
    """一条长碎布，从 at（相对轴心）垂下来，朝着 phi 那边。"""
    phi, r, z = at; m = max(int(round(wide / step)) + 1, 3); n = int(long / step) + 1; x = (np.arange(m) - (m - 1) / 2) * step; c, s_ = math.cos(phi), math.sin(phi); top = np.stack([r * s_ + x * c, -r * c + x * s_, np.full(m, z)], -1); t = np.arange(n) * step; X = top[None] + np.stack([0 * t, 0 * t, -t], -1)[:, None]; g = lambda f, q: fbm(np.stack([t * f, 0 * t, 0 * t + q], -1), seed, 3); u = t / long; half = wide / 2 * (1 - .15 * ss(0, .4, u)) * (1 - ss(.45, 1.02, u) ** 1.4) + .004; mid = (tip - .5) * wide * ss(.3, 1, u); L, R = mid - half - .045 * g(6, 1.0), mid + half + .045 * g(6, 5.0); d = np.minimum(x[None] - L[:, None], R[:, None] - x[None]); d = np.minimum(d, (long - t)[:, None]); hole = d < -1.6 * step; hole[:2] = False; return Layer(name, cloth.Panel(X + [AXIS[0], AXIS[1], 0], step, hole=hole, bend=3e-5), d, dye, np.arange(m), top)
def sash(name, mid, half, deep, drop, dye, seed, m=76, n=52, folds=7, tip=.55, lean=.12):
    """裹在胯上兜着的一块：两头收在胯边，当中往下坠，底下是个尖。弧褶照图捏：一道从左胯来、一道从右胯来，过了当中就化进布里，越往下越深。摊平了就是捏好的样子，动起来才当布算。
    mid、half：正对着哪边、往两边各绕多少；deep：当中坠多深；drop：左右两头各占多高；lean：最深的地方偏多少。"""
    g = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(-1, 1, m), np.linspace(0, 1, n)); phi = mid + u * half; e = np.abs(np.clip((u - lean) / (1 - lean * np.sign(u - lean)), -1, 1)); hang = 1 - e ** 1.75; z = WAIST + .012 - (drop[0] * (1 - u) / 2 + drop[1] * (1 + u) / 2) * v - deep * v ** .72 * hang; q = v + .035 * fbm(np.stack([u * 1.6, v * 2.0, 0 * u], -1), seed, 2); lift = 0 * u
    for k in range(folds):          # 一道褶：正面缓、底下陡，像水波
        at = ((k + .55) / folds) ** .92 + g.uniform(-.02, .02); side = 1 if (k + seed) % 2 else -1; at = at + g.uniform(-.045, .045); wide_ = g.uniform(.45, .85); d = (q - at - g.uniform(.10, .20) * side * u * (1 - .6 * v)) * folds; w = np.where(d < 0, np.exp(-(d / wide_) ** 2), np.exp(-(d / (.62 * wide_)) ** 2)); lift = lift + w * (.030 + .022 * at) * g.uniform(.45, 1.35) * (.18 + .82 * ss(-.75, .25, -side * u)) * (.45 + .55 * hang)
    t_ = np.maximum(WAIST - HIP - z, 0); out = .018 + np.maximum(.056 * ss(.05, .42, v), .052 + .20 * t_ - np.maximum(WAIST - HIP - np.maximum(z, WAIST - .40), 0) * .05) * ss(.05, .42, v) + lift * ss(0, .10, v)
    X = ring(phi, 0, np.maximum(z, WAIST - .40)); X += np.stack([out * np.sin(phi), -out * np.cos(phi), 0 * out], -1); X[..., 2] = z; t = v * (deep + .2); wide = (deep + .2) * (1 - tip * np.abs(u - lean) ** 1.6) - .015 + .05 * fbm(np.stack([u * 3.5, 0 * u + 2, 0 * u], -1), seed + 1, 3); d = wide - t; hole = d < -.03; hole[0] = False; hole[:, [0, -1]] = False; i = np.arange(n) * m; return Layer(name, cloth.Panel(X + [AXIS[0], AXIS[1], 0], home=X, hole=hole, bend=2e-6, shear=1e-7), d, dye, np.r_[np.arange(m), i[1:], i[1:] + m - 1], np.vstack([X[0], X[1:, 0], X[1:, -1]]), .30 * (1 - ss(.60, 1.0, v)) + .010)
def flap(name, a, b, wide, long, corner, dye, seed, step=.035, grow=.014, short=.5):
    """腰侧搭下来的一片：上头从 a 到 b 抽着褶钉在腰上，压着前兜的两头；下头斜着撕，一个角最长。corner：角在几成。"""
    m = max(int(wide / step) + 1, 8); n = int(long / step) + 1; s = np.linspace(0, 1, m); t = np.arange(n) * step; phi = a + (b - a) * s; top = ring(phi, grow + .008 * np.sin(s * math.pi * 7), WAIST - .005); L0 = np.linalg.norm(np.diff(top, axis=0), axis=1).sum() * 1.35; w = L0 + (wide - L0) * ss(0, .8, t / long)[:, None]; home = np.stack([(s - .5) * w, 0 * w * s, np.broadcast_to(-t[:, None], (n, m))], -1); X = top[None] + np.stack([.24 * t[:, None] * np.sin(phi), -.24 * t[:, None] * np.cos(phi), np.broadcast_to(-.97 * t[:, None], (n, m))], -1)
    g = lambda f, q: fbm(np.stack([np.broadcast_to(s * wide * f, (n, m)), np.broadcast_to(t[:, None] * f, (n, m)), np.full((n, m), float(q))], -1), seed + q, 3); end = long * (1 - (1 - short) * np.where(s < corner, (corner - s) / corner, (s - corner) / (1 - corner)) ** .8); d = np.minimum(np.minimum(s * w, (1 - s) * w) + .01, (end - t[:, None]) * .7) + .022 * g(5, 0) + .016 * g(14, 3); d = np.where(t[:, None] < .08, np.maximum(d, .02), d); hole = d < -1.5 * step; hole[:2] = False; return Layer(name, cloth.Panel(X + [AXIS[0], AXIS[1], 0], home=home, hole=hole, bend=2e-5), d, dye, np.arange(m), top)
def layers(step=.04):
    """从里到外。"""
    k = .04 / step; P = [int(round(q * k)) for q in (20, 18, 16)]
    I = [(.02, .15, .9, .8, .62, 2.05), (.15, .30, .8, 1.0, .40, 1.70), (.30, .44, 1.0, .7, .55, 2.30), (.44, .60, .7, .9, .35, 1.80), (.60, .74, .9, .8, .6, 2.20), (.74, .88, .8, .9, .5, 1.65), (.88, 1.02, .9, .9, .4, 2.0)]
    O1 = [(.04, .17, .95, .70, .30, 1.95), (.17, .30, .70, 1.05, .65, 1.50), (.30, .43, 1.05, .8, .45, 2.05), (.43, .57, .8, .95, .6, 1.62), (.57, .70, .95, .75, .4, 2.00), (.70, .86, .75, .95, .62, 1.45), (.86, 1.04, .95, .95, .4, 1.85)]
    O2 = [(.08, .25, .42, .60, .35, 1.30), (.25, .41, .60, .40, .6, .95), (.41, .58, .40, .55, .45, 1.38), (.58, .75, .55, .45, .55, 1.00), (.75, .92, .45, .50, .4, 1.24), (.92, 1.08, .50, .42, .6, .90)]
    L = [skirt('里', 1.35, .85, 2.35 - HIP, P[0] * 8, .004, I, '里', 11, step, pleats=P[0]), skirt('中', 1.45, 1.0, 2.1 - HIP, P[1] * 8, .011, O1, '白', 23, step, pleats=P[1]), skirt('外', 1.40, 1.15, 1.42 - HIP, P[2] * 8, .018, O2, '白', 37, step, pleats=P[2]), sash('前兜', .02, 1.42, .66, (.09, .07), '兜', 5, m=100, n=84, folds=9, tip=.34), sash('后兜', math.pi - .02, 1.70, .40, (.23, .27), '兜', 8, n=40, folds=7, tip=.45, lean=-.15), flap('左片', -2.35, -.92, .62, 1.12, .30, '白', 71), flap('右片', .95, 2.30, .56, .92, .66, '白', 83)]
    for i, (phi, r, wide, long, tip, dye) in enumerate(((-.25, .15, .11, 3.0, .3, '里'), (.75, .19, .09, 2.55, .7, '里'), (2.3, .18, .13, 2.85, .5, '白'), (-1.7, .19, .08, 2.35, .4, '里'), (3.6, .17, .10, 2.6, .6, '里'))): L.append(strip(f'条{i}', (phi, r, WAIST - .82), wide, long, dye, 51 + i, .03 / k, tip))
    return L


# ---------- 转 ----------
TURN = 2.8          # 转稳了几秒一圈。下头几个时刻都要落在存的那一格上（十分之一秒），一圈圈才接得上
FAST = 2 * math.pi / TURN; START, BRAKE = 1.2, 1.6          # 一秒几弧度；起来、刹住各用几秒
T1 = TURN + START / 2; T2 = T1 + TURN; T3 = T2 + TURN + BRAKE / 2; END = T3 + 3.0          # 起：转满第一圈；转：再一圈，可以来回放；停：最后一圈里刹住，再荡一会儿
def angle(t):
    """第 t 秒转到几弧度：起 1 圈、转 1 圈、停 1 圈。"""
    f = lambda u: u * u * u * (1 - u / 2)          # ss 的积分
    if t < START: return FAST * START * f(t / START)
    if t < T3 - BRAKE: return FAST * (t - START / 2)
    u = min((t - (T3 - BRAKE)) / BRAKE, 1); return 6 * math.pi - FAST * BRAKE * f(1 - u)
def spun(P, a): c, s = math.cos(a), math.sin(a); return np.stack([c * P[..., 0] - s * P[..., 1], s * P[..., 0] + c * P[..., 1], P[..., 2]], -1)          # 绕轴心转


def run(step=.04, every=EVERY, spin=True):
    """返回 (层, 布, [(秒, 角度, 全部点)…])。"""
    t0 = time.time(); L = layers(step); pin = []; at = []; c = cloth.Cloth([q.panel for q in L], thick=.0155, reach=.027, subs=16, air=3.0, slip=.6, fast=9, cling=.12, rub=.3); [(pin.append(q.panel.at + q.pin), at.append(q.at)) for q in L]; pin, at = np.concatenate(pin), np.vstack(at); O = A(AXIS[0], AXIS[1], 0); B = trunk(); c.solid(np.c_[B[:, :3], B[:, 3:] + .008], AXIS[:2]); c.hold(pin, at + O); c.hug[:] = np.concatenate([q.hug.ravel() for q in L]); c.shape[:] = c.x - O; print(len(c.x), '个点', int((c.w > 0).sum()), '个在动', flush=True); c.set.slip = 3.0
    for i in range(190): c.set.slip = 3.0 - 2.4 * ss(80, 170, i); c.go()
    print('垂好', round(time.time() - t0, 1), 's', flush=True); log = [(0.0, 0.0, c.x.copy())]
    if spin:
        for i in range(int(END * FPS)):
            t = (i + 1) / FPS; a = angle(t); c.go(spun(at, a) + O, turn=a)
            if (i + 1) % every == 0: log.append((t, a, c.x.copy()))
        print('转完', round(time.time() - t0, 1), 's', flush=True)
    return L, c, log


if __name__ == '__main__':
    step = float(sys.argv[1]) / 100 if len(sys.argv) > 1 and sys.argv[1][0].isdigit() else .04; L, c, log = run(step, spin='停' not in sys.argv)
    np.savez(f'{cloth.HOME}/裙C.npz', 秒=np.array([q[0] for q in log]), 角=np.array([q[1] for q in log]), P=np.array([q[2] for q in log], np.float32), 面=np.vstack([q.panel.tris() + q.panel.at for q in L]), 离=np.concatenate([q.away.ravel() for q in L]).astype(np.float32), 层=np.concatenate([np.full(q.away.size, i) for i, q in enumerate(L)]), 名=np.array([q.name for q in L]), 色=np.array([q.dye for q in L]), 边=c.side, 轴=AXIS, 布上=np.concatenate([q.on.reshape(-1, 2) + [i * .7, i * 1.3] for i, q in enumerate(L)]))
