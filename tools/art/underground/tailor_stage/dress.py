"""挂着的十四件裙子：前后都有的空心布壳，中间是人台的身子。能转、能升降。
正面的轮廓、褶子、颜色从用户那张图上来，鼓成一圈；背面没有图，借背对着人的那一件（裙B）的背；裙B 的正面借裙C 的。
每件自己一个轴心，在脖子顶上吊线的地方。图上的位置都按 1344×768 算。
用法：dress.py          存 WORK/stage/裙.npz"""
import math, os, sys, numpy as np, cv2
from scipy import ndimage as ni
from scipy.interpolate import PchipInterpolator as Pchip
import plan as p, kit as k, drape
sys.path.append(os.path.join(p.HERE, '..', 'wind_gallery'))
from kit import ss, unit, fbm
from walk import rod
A = p.A; SC = 2
FOLD = ((2.2, .003), (3.6, .012), (6.5, .028), (13, .042), (26, .034))          # 裙子的褶比幕布细
# trunk：身子每一行从图上第几列到第几列（不算胳膊）；neck、chest、waist：脖子根、胸、腰在第几行；bust：胸在哪、多大（像素）、鼓多高（米）；arms：袖子的轮廓；wires：铁丝胳膊；far：离镜头几米；back：背面借谁的；flat：裙摆前后有多扁
SPEC = {
    'A': dict(open=352, far=17.7, back='B', neck=253, chest=274, waist=292, flat=.62, bust=[(466, 274, 6.5, .055), (478.5, 272, 5.5, .050)],
              trunk=[(244.5, 468, 479.2), (250, 466.5, 479.4), (253, 462.5, 480.4), (256, 459.5, 484), (262, 459.3, 485.6), (267, 459, 487), (272, 457.9, 488), (278, 457.2, 487), (284, 456.4, 483), (288, 455.7, 480.2), (292.5, 455.0, 479.6)],
              arms=[[(451.5, 254), (456, 252.6), (459.6, 255), (460.4, 262), (459.8, 272), (457.4, 281), (452.5, 287), (446.5, 291.2), (444.4, 289), (446, 282), (449, 272), (450.6, 262)], [(480, 254.4), (485, 256.4), (489.5, 262), (491.2, 270), (494, 280.5), (492.4, 287.6), (489, 287.4), (485.6, 283), (487.4, 277), (488, 268), (484, 259)]], wires=[[(491.8, 286), (492.6, 298), (492.2, 306), (492, 313)]]),
    'B': dict(open=396, far=20.9, back='C', neck=327, chest=341, waist=357, flat=.85, bust=[],
              trunk=[(319, 585.9, 589.4), (323, 585.8, 589.8), (325.7, 585, 593.6), (328.6, 582.9, 595), (331.4, 579.3, 595.4), (334.3, 576.4, 595.7), (337, 574.6, 595), (341.4, 575, 593.6), (345.7, 576, 591.9), (350, 577, 590.4), (354.3, 578, 590.8), (357, 577.4, 591.9), (361.4, 571.6, 594.3)],
              arms=[], balls=[(597, 331, 3.0)], wires=[[(572.4, 337), (571.6, 345), (570.8, 354), (571, 362)], [(599.6, 333), (601.4, 348), (602, 358), (602, 366), (604, 390), (607, 420)]]),
    'C': dict(open=398, far=20.7, back='B', neck=336, chest=350, waist=367, flat=.85, bust=[(762.5, 350, 5.0, .062), (774.5, 350, 5.0, .062)],
              trunk=[(328, 762.4, 771.9), (332, 762.2, 772), (334.7, 761.8, 772.9), (336.9, 759.3, 775.7), (339, 756.9, 779.3), (341, 755.2, 780.7), (344.7, 755, 781.4), (349, 756, 781), (353.3, 757.9, 779.3), (357.6, 759.3, 777.4), (361.9, 760.3, 776.4), (367, 760.4, 776.7), (370.4, 758.6, 778.9)],
              arms=[], balls=[(752.6, 343.6, 2.9), (782, 344, 2.7)], wires=[[(752, 346), (749.6, 355), (748.4, 364), (748, 378), (747, 392)], [(782.4, 347), (784.4, 358), (785.2, 370), (785.4, 380), (786, 395)]]),
    'D': dict(open=396, far=20.7, back='B', neck=337, chest=352, waist=367, flat=.80, bust=[(921.5, 352, 5.5, .060), (932, 352, 5.5, .030)],
              trunk=[(328, 924.8, 932.4), (331, 924.4, 933), (334.3, 924.4, 934.4), (337, 923.4, 937.4), (340, 921, 940.7), (342.9, 918.6, 941.7), (347, 916, 941.7), (351.4, 915, 941.2), (355.7, 915.3, 941), (360, 916.9, 940.7), (364.3, 919.7, 940), (367, 921, 939.6), (370, 919.3, 940)],
              arms=[[(921, 339.6), (922, 342), (918.6, 347), (917, 354), (915.6, 361.4), (911.6, 361.4), (911, 356), (913, 348.6), (917, 342.6)]], wires=[[(915.8, 358), (915.6, 367), (915.2, 376)]]),
    'E': dict(open=470, far=21.6, back='B', neck=409, chest=422, waist=440, flat=.80, bust=[(336, 422, 5.5, .055), (346.6, 420, 4.6, .050)],
              trunk=[(402.4, 333.4, 341), (407, 333, 341.4), (409, 330.4, 343.6), (411.3, 328.6, 347.1), (414.9, 328.2, 348.9), (419, 328.4, 350), (423.4, 329, 349.7), (427.7, 329.4, 348.2), (433.4, 329.8, 346.9), (439, 329.8, 346.4), (442, 329, 347.4)],
              arms=[[(323.6, 409.6), (328.4, 408.6), (330.6, 414), (330.8, 428), (330, 440), (328, 455), (327, 466), (327.4, 473), (326.4, 480), (324.6, 486.4), (321, 485.6), (319.8, 480), (312.4, 481), (314, 468), (317, 453), (319, 438), (320.4, 424), (321, 414)]], wires=[]),
}
# 后头九件小的：脖子顶、腰、裙摆放开的地方在第几行，离镜头几米，借谁的背
SMALL = {'裙1': (536, 555, 26.5), '裙2': (483.5, 503, 27.0), '裙3': (384.5, 414, 28.5), '裙4': (467.5, 494, 29.6), '裙5': (480.5, 501, 30.0), '裙6': (342.5, 370, 28.8), '裙7': (465.5, 488, 26.5), '裙8': (565.5, 580, 26.8), '裙9': (567.5, 582, 26.0)}
_g = np.linspace(-math.pi / 2, math.pi / 2, 181); _G = .5 * np.sin(_g) + _g / math.pi; turn = lambda s: np.interp(s, _G, _g)          # 图上横着几成 → 绕到第几度：边上那一截匀开一点，转过来不会拉成丝


def body(n):
    """这件裙子在图上的实心部分（两倍图）。"""
    c, a, at = drape.layer(n); m = (a > .55).astype(np.uint8); _, l, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))); return l == 1 + st[1:, 4].argmax(), at
class Env:
    """一件裙子的外壳：每一行当中在哪、半边多宽、前后多厚。"""
    def __init__(s, rows, l, r, ratio): s.v, s.c, s.w, s.k = np.asarray(rows, float), (np.asarray(l, float) + r) / 2, np.maximum((np.asarray(r, float) - l) / 2, .05), ratio
    def C(s, v): return np.interp(v, s.v, s.c)
    def Wd(s, v): return np.interp(v, s.v, s.w)
    def K(s, v): return np.interp(v, s.v, s.k)
def hull(m, at, v0, v1, narrow=.10, calm=7.0):
    """裙摆的外壳：从第 v0 行往下，贴着轮廓的外边走，往里收得很慢，碎布条才像挂在一圈上。"""
    y = np.arange(v0, v1, .5); j = np.clip(((y - at[1]) * SC).astype(int), 0, m.shape[0] - 1); ok = m[j].any(1); L = np.where(ok, m[j].argmax(1), 1e9) / SC + at[0]; R = np.where(ok, m.shape[1] - m[j][:, ::-1].argmax(1), -1e9) / SC + at[0]; q = int(calm * 2); L, R = ni.minimum_filter1d(L, q, mode='nearest'), ni.maximum_filter1d(R, q, mode='nearest')
    for i in range(1, len(y)): L[i] = min(L[i], L[i - 1] + narrow * .5); R[i] = max(R[i], R[i - 1] - narrow * .5)
    return y, ni.gaussian_filter1d(L, calm, mode='nearest'), ni.gaussian_filter1d(R, calm, mode='nearest')
def shell(n, q):
    """五件大的：身子照量好的一行行来，裙摆照轮廓。返回 (外壳, 实心部分, 左上角, 从第几行往下是敞开的)。"""
    m, at = body('裙' + n); T = np.array(q['trunk'], float); low = np.nonzero(m.any(1))[0][-1] / SC + at[1] + 1; m2 = m.copy()
    for P in q['arms']: M_ = np.zeros(m.shape, np.uint8); cv2.fillPoly(M_, [((A(*P) - at) * SC).round().astype(np.int32)], 1); M_[int((q['waist'] + 6 - at[1]) * SC):] = 0 if n != 'E' else M_[int((q['waist'] + 6 - at[1]) * SC):]; m2 &= ~(M_ > 0)
    join_ = T[-1, 0]; y, L, R = hull(m2, at, join_ + 3, low); e = ss(join_ + 3, join_ + 16, y); L, R = np.minimum(L, L * e + (1 - e) * (T[-1, 1] - (y - join_) * .9)), np.maximum(R, R * e + (1 - e) * (T[-1, 2] + (y - join_) * .9)); v = np.arange(T[0, 0], join_ + .1, .5); rows = np.r_[v, y]; l = np.r_[Pchip(T[:, 0], T[:, 1])(v), L]; r = np.r_[Pchip(T[:, 0], T[:, 2])(v), R]; l[len(v) - 6:], r[len(v) - 6:] = ni.gaussian_filter1d(l, 3, mode='nearest')[len(v) - 6:], ni.gaussian_filter1d(r, 3, mode='nearest')[len(v) - 6:]
    f = q['flat']; K = np.interp(rows, [T[0, 0], q['neck'], q['neck'] + 5, q['chest'], q['waist'], q['waist'] + 25, low], [.95, .72, .52, .66, .78, f, f]); return Env(rows, l, r, K), m2, at, q['open']


def outline(e, m, at, free, step):
    """展开的一片布的边：上半截顺着外壳，下半截照图上碎开的边。都在图上的位置。"""
    v0 = e.v[0]; n = max(int((free - v0) / step), 3); v = np.linspace(v0, free, n + 1); j = int((free - at[1]) * SC); q = m.copy(); q[:max(j, 0)] = False; x0, x1 = (int(np.clip((e.C(free) + s * e.Wd(free) - at[0]) * SC, 1, m.shape[1] - 2)) for s in (-1, 1)); q[max(j, 0):max(j, 0) + 3, x0:x1 + 1] = True; q = cv2.resize(cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.0), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR) > .5; _, l, st, _ = cv2.connectedComponentsWithStats(q.astype(np.uint8)); b = l == l[min((max(j, 0) + 1) * 2, q.shape[0] - 1), x0 + x1]; c = max(cv2.findContours(b.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(float) / (2 * SC) + at
    a = np.argmin(np.hypot(c[:, 0] - (e.C(free) - e.Wd(free)), (c[:, 1] - free) * 3)); c = np.roll(c, -a, 0); b = np.argmin(np.hypot(c[:, 0] - (e.C(free) + e.Wd(free)), (c[:, 1] - free) * 3)); one, two = c[:b + 1], np.vstack([c[b:], c[:1]])[::-1]; c = one if one[:, 1].mean() > two[:, 1].mean() else two; c = np.stack([ni.gaussian_filter1d(c[:, i], 2.0, mode='nearest') for i in (0, 1)], 1); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = np.linspace(0, s[-1], max(int(s[-1] / step), 8)); c = np.stack([np.interp(t, s, c[:, i]) for i in (0, 1)], 1)[1:-1]; c[:, 1] = np.maximum(c[:, 1], free + .2); c[:, 0] = np.clip(c[:, 0], e.C(c[:, 1]) - e.Wd(c[:, 1]), e.C(c[:, 1]) + e.Wd(c[:, 1]))
    top = np.linspace(-1, 1, max(int(2 * e.Wd(v0) / step), 5) + 1)[1:-1]; L = np.c_[e.C(v) - e.Wd(v), v]; R = np.c_[e.C(v) + e.Wd(v), v]; return np.vstack([L, c, R[::-1], np.c_[e.C(v0) + top[::-1] * e.Wd(v0), np.full(len(top), v0)]])
def cut(P, step):
    import triangle
    P = P[np.r_[True, np.hypot(*np.diff(P, axis=0).T) > 1e-3]]; i = np.arange(len(P)); T = triangle.triangulate(dict(vertices=P, segments=np.c_[i, (i + 1) % len(P)]), f'pq25a{step * step * .55:.3f}'); return T['vertices'], T['triangles']


def lay(e, X, side, far, name, uv, much, bumps=(), hem=None, seed=0, rag=.035):
    """把展开的布绕到外壳上。X：展开图上的点；side：1 正面，-1 背面；uv：这一点的颜色在图上哪儿。返回台上的点。"""
    v = X[:, 1]; s = np.clip((X[:, 0] - e.C(v)) / e.Wd(v), -1, 1); a = turn(s); w = e.Wd(v) * far / p.F; r = e.K(v); c, al, at = drape.layer(name); H = _fold(name); edge = 1 - np.abs(s) ** 8; h = drape.pick(H, uv[:, 0], uv[:, 1], at) * much(v) * edge
    for bu, bv, br, bh in bumps: h = h + bh * np.exp(-((uv[:, 0] - bu) ** 2 + ((uv[:, 1] - bv) * 1.05) ** 2) / (br * br)) * edge
    if hem is not None: h = h + rag * ss(hem, hem + 60, v) * fbm(np.c_[X[:, 0] * .06 + seed, v * .025, np.full(len(v), side * 3.0)], 3 + seed, 2) * 2
    n = np.stack([np.sin(a), np.cos(a) / np.maximum(r, .2)], 1); n /= np.linalg.norm(n, axis=1)[:, None]; x = np.sin(a) * w + n[:, 0] * h; y = r * np.cos(a) * w + n[:, 1] * h; C = p.at(e.C(v), v, far); return C + np.stack([x * side, -y * side, 0 * x], 1) if side > 0 else C + np.stack([-x, y, 0 * x], 1)
def seam(e, front, eb, back, X, s, fro):
    """背面快到边上的地方，深浅慢慢换成正面那条边的深浅，转到侧面看不出一条缝。"""
    v = X[:, 1]; o = np.ones(len(v))
    for t in (-1, 1):
        r = np.arange(e.v[0], e.v[-1], 1.0); f, b = (ni.gaussian_filter1d(np.mean([drape.pick(drape.lum(drape.layer(n)[0]), g.C(q) + z * d * g.Wd(q), q, drape.layer(n)[2]) for d in (.80, .87, .94)], 0), 4, mode='nearest') for n, g, z, q in ((front, e, t, r), (back, eb, -t, fro(r)))); k_ = np.clip(f / np.maximum(b, .02), .30, 2.4); o *= 1 + (np.interp(v, r, k_) - 1) * ss(.40, .95, -t * s)
    return o
_F = {}
def _fold(n):
    if n not in _F: c, a, at = drape.layer(n); m = a > .55; _F[n] = drape.folds(drape.lum(c), a, FOLD, flow=5) * ss(0, 6, ni.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1])          # 碎边上不鼓，免得像化了的蜡
    return _F[n]


def gown(n, step=1.6, back=2.2):
    """一件大裙子。返回 [(点, 三角, 哪一层图, 图上的位置, 深浅)…]：正面、背面、袖子、脖子顶、肩上的球；和它的外壳。"""
    q = SPEC[n]; far = q['far']; e, m, at, free = shell(n, q); d = q['back']; eb, mb, atb, freeb = shell(d, SPEC[d]); o = []; T0, T1 = q['trunk'][0][0], q['waist']; D0, D1 = SPEC[d]['trunk'][0][0], SPEC[d]['waist']; much = lambda v: .40 + .60 * ss(T1 - 3, T1 + 14, v)
    X, F = cut(outline(e, m, at, free, step), step); V = lay(e, X, 1, far, '裙' + n, X, much, q['bust'], free, ord(n)); o.append((V, F[:, ::-1], '裙' + n, X))
    # 背面：借来的那件，每一行对着横过来几成、从脖子到腰到底各对各的
    end = lambda e_: e_.v[-1]; to = lambda v: np.interp(v, [D0, D1, end(eb)], [T0, T1, max(end(e) - 14, T1 + 60)]); fro = lambda v: np.interp(v, [T0, T1, max(end(e) - 14, T1 + 60)], [D0, D1, end(eb)]); P = outline(eb, mb, atb, freeb, step); s = (P[:, 0] - eb.C(P[:, 1])) / eb.Wd(P[:, 1]); v = to(P[:, 1]); Q = np.c_[e.C(v) + s * e.Wd(v), v]; f2 = to(freeb); n_ = max(int((free - e.v[0]) / step), 3); vs = np.linspace(e.v[0], free, n_ + 1); vs = vs[vs < f2 - .3]; k0, k1 = (np.hypot(P[:, 0] - (eb.C(freeb) + t * eb.Wd(freeb)), P[:, 1] - freeb).argmin() for t in (-1, 1)); low = Q[k0:k1 + 1]; low = low[np.r_[True, np.hypot(*np.diff(low, axis=0).T) > back * .5]]; top = np.linspace(-1, 1, max(int(2 * e.Wd(e.v[0]) / step), 5) + 1)[1:-1]
    P = np.vstack([np.c_[e.C(vs) - e.Wd(vs), vs], low, np.c_[e.C(vs) + e.Wd(vs), vs][::-1], np.c_[e.C(e.v[0]) + top[::-1] * e.Wd(e.v[0]), np.full(len(top), e.v[0])]]); X, F = cut(P, back); s = np.clip((X[:, 0] - e.C(X[:, 1])) / e.Wd(X[:, 1]), -1, 1); vd = fro(X[:, 1]); uv = np.c_[eb.C(vd) + s * eb.Wd(vd) * .985, vd]; V = lay(e, X, -1, far, '裙' + d, uv, much, (), f2, ord(n) + 7); o.append((V, F[:, ::-1], '裙' + d, uv, seam(e, '裙' + n, eb, '裙' + d, X, s, fro)))
    # 脖子顶上封口
    a = np.linspace(0, 2 * math.pi, 25)[:-1]; w = e.Wd(e.v[0]) * far / p.F; C = p.at(e.C(e.v[0]), e.v[0], far); R = [C + np.stack([np.cos(a) * w * r, np.sin(a) * w * r * e.k[0], 0 * a + z], 1) for r, z in ((1, 0), (.90, .012), (.45, .020))] + [C[None] + [0, 0, .022]]; V = np.vstack(R); i = np.arange(24); j = (i + 1) % 24; F = np.vstack([np.r_[np.c_[i + 24 * q_, j + 24 * q_, i + 24 * q_ + 24], np.c_[j + 24 * q_, j + 24 * q_ + 24, i + 24 * q_ + 24]] for q_ in (0, 1)] + [np.c_[i + 48, j + 48, np.full(24, 72)]]); o.append((V, F, '裙' + n, np.c_[e.C(e.v[0]) + (V[:, 0] - C[0]) * p.F / far * .8, np.full(len(V), e.v[0] + 2.2)]))
    for i, P in enumerate(q['arms']): o += puff(n, P, far, step * .9, .8, -.04 if i == 0 else .02)
    for u, v, r in q.get('balls', ()): g = k.lathe([(max(math.sin(t), .02) * r * far / p.F, -math.cos(t) * r * far / p.F) for t in np.linspace(0, math.pi, 8)], 12); V, F, _ = g.tris(); C = p.at(u, v, far); o.append((V + C, F, '裙' + n, np.c_[u + V[:, 0] * p.F / far * .85, v - V[:, 2] * p.F / far * .85]))
    return o, e
def puff(n, P, far, step, ratio, push):
    """一只袖子：照轮廓鼓成两面。"""
    P = A(*P); v = np.arange(P[:, 1].min() + .3, P[:, 1].max() - .2, .5); M_ = np.zeros((900 * 4, 4), np.uint8); lo, hi = np.full(len(v), 1e9), np.full(len(v), -1e9); Q = np.vstack([P, P[:1]])
    for a, b in zip(Q[:-1], Q[1:]):
        if abs(b[1] - a[1]) < 1e-6: continue
        t = (v - a[1]) / (b[1] - a[1]); ok = (t >= 0) & (t <= 1); u = a[0] + t * (b[0] - a[0]); lo[ok] = np.minimum(lo[ok], u[ok]); hi[ok] = np.maximum(hi[ok], u[ok])
    lo, hi = ni.gaussian_filter1d(lo, 2, mode='nearest'), ni.gaussian_filter1d(hi, 2, mode='nearest'); e = Env(v, lo, hi, np.full(len(v), ratio)); r = np.linspace(v[0], v[-1], max(int((v[-1] - v[0]) / step), 4) + 1); t = lambda x: np.linspace(-1, 1, max(int(2 * e.Wd(x) / step), 2) + 1)[1:-1]; E = np.vstack([np.c_[e.C(r) - e.Wd(r), r], np.c_[e.C(r[-1]) + t(r[-1]) * e.Wd(r[-1]), np.full(len(t(r[-1])), r[-1])], np.c_[e.C(r) + e.Wd(r), r][::-1], np.c_[e.C(r[0]) + t(r[0])[::-1] * e.Wd(r[0]), np.full(len(t(r[0])), r[0])]]); X, F = cut(E, step); return [(lay(e, X, s, far, '裙' + n, X, lambda v: .8 + 0 * v) + [0, push, 0], F[:, ::-1], '裙' + n, X) for s in (1, -1)]
def small(n, step=3.0):
    """后头一件小的。"""
    v0, waist, far = SMALL[n]; m, at = body(n); m[:int((v0 - at[1]) * SC)] = False; low = np.nonzero(m.any(1))[0][-1] / SC + at[1] + 1; o = []
    y, L, R = hull(m, at, v0 + .5, low, .05, 2.0); e = Env(y, L, R, np.interp(y, [v0, v0 + 6, waist, low], [.9, .55, .8, .8])); free = waist + (low - waist) * .30; X, F = cut(outline(e, m, at, free, step), step); much = lambda v: .7 + 0 * v; o.append((lay(e, X, 1, far, n, X, much, (), free, 1, .08), F[:, ::-1], n, X))
    eb, mb, atb, freeb = shell('B', SPEC['B']); fro = lambda v: np.interp(v, [v0, waist, low], [SPEC['B']['trunk'][0][0], SPEC['B']['waist'], eb.v[-1]]); V, G = X.copy(), F; s = np.clip((X[:, 0] - e.C(X[:, 1])) / e.Wd(X[:, 1]), -1, 1); vd = fro(X[:, 1]); uv = np.c_[eb.C(vd) + s * eb.Wd(vd) * .96, vd]; X2 = np.c_[e.C(X[:, 1]) + s * e.Wd(X[:, 1]), X[:, 1]]; o.append((lay(e, X2, -1, far, '裙B', uv, much, (), free, 4, .08), G[:, ::-1], '裙B', uv, seam(e, n, eb, '裙B', X, s, fro))); return o, e


def train(step=5.0):
    """裙A 腰后拖出去的一大片黑纱：从腰往左后方淌下来，边上碎开。返回 (点 (行, 列, 3), 横着几成, 竖着几成)。"""
    n, m = 64, 30; t = np.linspace(0, 1, n)[:, None]; s = np.linspace(0, 1, m); L = k.spline(A((455, 290), (437, 320), (416, 362), (400, 410), (389, 470), (383, 545)), 20); R = k.spline(A((462, 292), (459, 325), (452, 368), (446, 415), (440, 465), (436, 520)), 20); f = lambda C, t: np.stack([np.interp(t, np.linspace(0, 1, len(C)), C[:, i]) for i in (0, 1)], -1); E = f(L, t[:, 0])[:, None] * (1 - s[None, :, None]) + f(R, t[:, 0])[:, None] * s[None, :, None]; E[..., 1] += 34 * t * fbm(np.stack([np.broadcast_to(s * 5, (n, m)), 0 * E[..., 0], 0 * E[..., 0]], -1), 8, 2) * 2; w = .035 + .075 * t; d = 17.7 + .20 + .75 * t * (1 - s) + .30 * t + w * np.sin(2 * math.pi * (s * 6.5 + .5 * fbm(np.stack([s * 3 + 0 * t, t * 1.5 + 0 * s, 0 * E[..., 0]], -1), 5, 2))); return p.at(E[..., 0], E[..., 1], d), np.broadcast_to(s, (n, m)), np.broadcast_to(t, (n, m))


# ---------- 线 ----------
def lines():
    """每件的线：{名: [(一串图上的点, 粗几毫米, 是不是顺着升降缩放的吊线)…]}。"""
    o = {}; up = lambda P: (P, 5, True); o['A'] = [up([(473, 244.5), (473, 228), (472, 205), (470.5, 185), (469.5, 165), (469, 100), (468.3, 44), (465.5, -60)]), up([(474, 224), (476, 210), (478.5, 190), (480.5, 175), (482.5, 150), (484.5, 130), (487.5, 100), (492, 68), (497, 32), (505, -60)]), up([(473, 218), (474.5, 200), (476, 180), (478, 160), (479.3, 140), (483.5, 50), (488, -60)])]
    o['B'] = [up([(587.4, 308), (586.2, 280), (585.8, 240), (584.4, 200), (583, 150), (581.5, 80), (578, -60)]), up([(586.3, 260), (586.9, 240), (588, 200), (590.1, 150), (591.3, 110), (592.3, 60), (595, -60)])]; o['C'] = [up([(767.5, 328), (767.5, 261), (765, 240), (764, 200), (763.2, 150), (763.7, 70), (763.8, -60)]), up([(767.5, 261), (770, 235), (772, 195), (774, 150), (777, 90), (780, 50), (784, -60)]), up([(767.5, 261), (767.8, 150), (768, 80), (769.8, -60)])]; o['D'] = [up([(928, 328), (927, 300), (926.8, 252), (926, 205), (925, -60)]), up([(927, 300), (929.8, 256), (931, 210), (936, -60)]), up([(926.6, 296), (923.7, 246), (922, 200), (917, -60)])]; o['E'] = [up([(337, 392), (337.4, 370), (338, 340), (339, 250), (341, -60)])]
    o['B'] += [([(584, 505), (583.4, 540), (583, 580), (583, 617)], 5, False), ([(583, 582), (580, 602), (577, 616)], 3, False), ([(583, 582), (586.4, 602), (590, 616)], 3, False), ([(573, 498), (574, 540), (573, 580), (569, 614)], 3, False), ([(596, 502), (595.4, 540), (596, 580), (598, 600)], 3, False)]; o['C'] += [([(766, 520), (765, 550), (764.4, 585), (764, 617)], 5, False), ([(758, 497), (757.6, 540), (757, 575), (752, 612)], 3, False), ([(774, 534), (775, 560), (777, 590), (782, 613)], 3, False)]; o['A'] += [([(452, 498), (453, 540), (452.4, 575), (454, 604)], 4, False), ([(459, 503), (460, 535), (459, 570), (462, 596)], 4, False), ([(448, 500), (449, 520), (450, 548)], 3, False)]; o['D'] += [([(926, 500), (925, 530), (921, 562)], 3, False), ([(944, 512), (946, 540), (950, 564)], 3, False)]; o['E'] += [([(329, 606), (329.6, 616), (330, 624)], 3, False)]
    return o


def build():
    """{名: dict(壳=[…], 线=[(点, 粗米, 吊线)…], 轴=(x, y, z))}。"""
    o = {}; Ln = lines()
    for n, q in SPEC.items(): S, e = gown(n); far = q['far']; W_ = [(p.at(*A(*P).T, far), 4e-3, False) for P in q['wires']]; o['裙' + n] = dict(壳=S, 线=[(k.spline(p.at(*A(*P).T, far), 5), r * 1e-3, up) for P, r, up in Ln[n]], 铁=[k.spline(P, 4) for P, _, _ in W_], 轴=p.at(e.C(e.v[0]), e.v[0], far))
    top = {'裙1': 400, '裙2': 440, '裙4': 380, '裙5': 390, '裙8': 480, '裙9': 480}
    for n, (v0, _, far) in SMALL.items(): S, e = small(n); u = e.C(v0); o[n] = dict(壳=S, 线=[(p.at(A(u, u - .6, u - 1.5), A(v0, (v0 - 80) / 2, -80), far), 4e-3, True)], 铁=[], 轴=p.at(u, v0, far))
    return o


if __name__ == '__main__':
    o = build(); os.makedirs(f'{p.WORK}/stage', exist_ok=True); Z = {}; tot = 0
    for n, q in o.items():
        Z[f'{n}|轴'] = q['轴']; c = 0
        for i, (V, F, l, uv, *深) in enumerate(q['壳']): Z[f'{n}|{i}|点'], Z[f'{n}|{i}|面'], Z[f'{n}|{i}|图'], Z[f'{n}|{i}|位'], Z[f'{n}|{i}|深'] = V, F, np.array(l), uv, 深[0] if 深 else np.ones(len(V)); c += len(F)
        for i, (C, r, up) in enumerate(q['线']): Z[f'{n}|线{i}'], Z[f'{n}|线{i}|粗'] = C, np.array([r, float(up)])
        for i, C in enumerate(q['铁']): Z[f'{n}|铁{i}'] = C
        tot += c; print(n, c, '面', end='；')
    P, s, t = train(); Z['黑纱|点'], Z['黑纱|s'], Z['黑纱|t'] = P, s, t; np.savez(f'{p.WORK}/stage/裙.npz', **Z); print('共', tot)
