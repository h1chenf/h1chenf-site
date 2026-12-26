"""挂着的十四件裙子：前后都有的空心布壳，中间是人台的身子。能转、能升降。
正面的轮廓、褶子、颜色从用户那张图上来，鼓成一圈；碎边、垂下来的线头靠图上的透明，不裁网。背面没有图，借背对着人的那一件（裙B）的背；裙B 的正面借裙C 的。
每件自己一个轴心，在脖子顶上吊线的地方。图上的位置都按 1344×768 算。
用法：dress.py          存 WORK/stage/裙.npz"""
import math, os, sys, numpy as np, cv2
from scipy import ndimage as ni
from scipy.interpolate import PchipInterpolator as Pchip
import plan as p, kit as k, drape
from kit import ss, unit, fbm
A = p.A; SC = 2
FOLD = ((2.2, .003), (3.6, .012), (6.5, .028), (13, .042), (26, .034))          # 裙子的褶比幕布细
# trunk：身子每一行从图上第几列到第几列（不算胳膊）；neck、chest、waist：脖子根、胸、腰在第几行；bust：胸在哪、多大（像素）、鼓多高（米）；ridge：衣裳上鼓起来的一道道，(折线, 多宽像素, 多高米)；arms：袖子的轮廓；skip：不算进裙摆的胳膊；wire：铁丝胳膊、脖子上的钉子、肩上的球，(当中那根线, 半边多宽)，照图做成总朝着镜头的窄条，转到侧面也不会没了；far：离镜头几米；back：背面借谁的；flat：裙摆前后有多扁
SPEC = {
    'A': dict(open=352, far=17.7, back='B', neck=253, chest=274, waist=292, flat=.62, bust=[(467, 274, 5.4, .066), (479.5, 272.5, 5, .066)], collar=[(458, 254), (462.6, 254), (467, 259), (472, 262), (478, 261.5), (483.4, 257.5), (487, 254)], ridge=[([(459.6, 263), (466, 265), (472, 267.5), (477.4, 271), (479.4, 275.5), (479.2, 281), (475.6, 288.6)], 1.2, .012), ([(462.8, 254), (467.4, 259.4), (472, 262.2), (478, 261.8), (483, 258)], 1.1, .008), ([(461, 291), (467, 286), (474, 282), (482, 279)], .9, .008), ([(458, 287), (464, 285), (470, 280.5)], .8, .007), ([(469, 291.5), (475, 287), (481, 283.5)], .8, .007)],
              trunk=[(244.5, 468, 479.2), (250, 466.5, 479.4), (253, 462.5, 480.4), (256, 459.5, 484), (262, 459.3, 485.6), (267, 459, 487), (272, 457.9, 488), (278, 457.2, 487), (284, 456.4, 483), (288, 455.7, 480.2), (292.5, 455.0, 479.6)],
              arms=[[(451.5, 254), (456, 252.6), (459.6, 255), (460.4, 262), (459.8, 272), (457.4, 281), (452.5, 287), (446.5, 291.2), (444.4, 289), (446, 282), (449, 272), (450.6, 262)], [(480, 254.4), (485, 256.4), (489.5, 262), (491.2, 270), (494, 280.5), (492.4, 287.6), (489, 287.4), (485.6, 283), (487.4, 277), (488, 268), (484, 259)]], wire=[([(492.6, 285), (492.5, 299), (491.7, 306), (490.8, 315)], 2.6)]),
    'B': dict(open=396, far=20.9, back='C', neck=327, chest=341, waist=357, flat=.85, bust=[], ridge=[([(587.5, 331), (586, 338), (584.6, 346), (584, 357)], 2.0, -.022), ([(578.5, 335.5), (581.5, 341), (582, 346.5)], 2.6, .014), ([(590, 339), (589.2, 343), (587.6, 348)], 2.4, .008)],
              trunk=[(319, 585.9, 589.4), (323, 585.8, 589.8), (325.7, 585, 593.6), (328.6, 582.9, 595), (331.4, 579.3, 595.4), (334.3, 576.4, 595.7), (337, 574.6, 595), (341.4, 575, 593.6), (345.7, 576, 591.9), (350, 577, 590.4), (354.3, 578, 590.8), (357, 577.4, 591.9), (361.4, 571.6, 594.3)],
              arms=[], skip=[[(597.5, 330), (607, 330), (607, 384), (602.4, 384), (598.8, 362)]], wire=[([(586.6, 300), (586, 312), (586.4, 328)], 5.2), ([(573, 334), (573, 343), (573.6, 353)], 3.4), ([(572.4, 356), (570.6, 366), (568, 378), (565.6, 388)], 2.4), ([(597, 325.5), (598.2, 333), (600.2, 344), (600.9, 356), (600.7, 366), (601.6, 376), (604, 388)], 4.0)]),
    'C': dict(open=398, far=20.7, back='B', neck=336, chest=350, waist=367, flat=.85, bust=[(762.8, 351.5, 4.9, .074), (774.2, 351.5, 4.9, .074)], ridge=[([(768.5, 349), (768.3, 356), (768.4, 366)], 1.2, -.012)], collar=[(752, 339), (757, 339.5), (762, 342), (767.5, 346), (773.2, 350.2), (776.4, 339), (786, 338)],
              trunk=[(328, 762.4, 771.9), (332, 762.2, 772), (334.7, 761.8, 772.9), (336.9, 759.3, 775.7), (339, 756.9, 779.3), (341, 755.2, 780.7), (344.7, 755, 781.4), (349, 756, 781), (353.3, 757.9, 779.3), (357.6, 759.3, 777.4), (361.9, 760.3, 776.4), (367, 760.4, 776.7), (370.4, 758.6, 778.9)],
              arms=[], skip=[[(744, 340), (750.6, 340), (750.2, 372), (749.6, 394), (744, 394)], [(784.0, 340), (790, 340), (790, 396), (786, 396), (784.6, 372)]], wire=[([(753.2, 338), (753, 353)], 4.2), ([(780.4, 338), (781, 353)], 4.0), ([(750.8, 346), (749.2, 355), (747.6, 365), (746.9, 378), (746.6, 395)], 2.4), ([(781, 348), (782.7, 358), (784, 370), (784.7, 382), (785.5, 396)], 2.4)]),
    'D': dict(open=396, far=20.7, back='B', neck=337, chest=352, waist=367, flat=.80, bust=[(921.5, 352.5, 5.2, .062), (932, 352.5, 5, .034)], collar=[(914, 337), (923.8, 336.6), (926.8, 339.6), (929.8, 341), (933.2, 338.4), (936, 335.8), (942, 336)], ridge=[([(937.4, 336.4), (934.2, 342.6), (931.2, 349.4), (928.2, 357.6), (925.6, 365.6)], 1.1, .014), ([(924.4, 337.2), (921.0, 341.4), (918.4, 347), (918.8, 355), (922.4, 362.4)], 1.0, .010)],
              trunk=[(328, 924.8, 932.4), (331, 924.4, 933), (334.3, 924.4, 934.4), (337, 923.4, 937.4), (340, 921, 940.7), (342.9, 918.6, 941.7), (347, 916, 941.7), (351.4, 915, 941.2), (355.7, 915.3, 941), (360, 916.9, 940.7), (364.3, 919.7, 940), (367, 921, 939.6), (370, 919.3, 940)],
              arms=[[(921, 339.6), (922, 342), (918.6, 347), (917, 354), (915.6, 361.4), (911.6, 361.4), (911, 356), (913, 348.6), (917, 342.6)]], wire=[([(916.4, 355), (915.6, 367), (915.6, 381)], 2.8)]),
    'E': dict(open=470, far=21.6, back='B', neck=409, chest=422, waist=440, flat=.80, bust=[(336.5, 423, 5.2, .066), (347, 421, 4.4, .064)], collar=[(327, 410), (335, 409.4), (338.4, 412.6), (341.8, 417), (342.6, 412), (343, 408.8), (350, 409)], ridge=[([(335.2, 409.4), (338.6, 412.6), (342.0, 417.0), (343.4, 421.4), (340.8, 427.0), (336.6, 432.4), (331.8, 438.0)], 1.1, .014), ([(331.0, 412), (330.6, 420), (331.4, 430)], .9, .008)],
              trunk=[(402.4, 333.4, 341), (407, 333, 341.4), (409, 330.4, 343.6), (411.3, 328.6, 347.1), (414.9, 328.2, 348.9), (419, 328.4, 350), (423.4, 329, 349.7), (427.7, 329.4, 348.2), (433.4, 329.8, 346.9), (439, 329.8, 346.4), (442, 329, 347.4)],
              arms=[[(323.6, 409.6), (328.4, 408.6), (330.6, 414), (330.8, 428), (330, 440), (328, 455), (327, 466), (327.4, 473), (326.4, 480), (324.6, 486.4), (321, 485.6), (319.8, 480), (312.4, 481), (314, 468), (317, 453), (319, 438), (320.4, 424), (321, 414)]], wire=[([(337.6, 366), (337.4, 386), (337.2, 405)], 7.5)]),
}
# 后头九件小的：脖子顶、腰、裙摆放开的地方在第几行，离镜头几米，借谁的背
SMALL = {'裙1': (536, 555, 26.5), '裙2': (483.5, 503, 27.0), '裙3': (384.5, 414, 28.5), '裙4': (467.5, 494, 29.6), '裙5': (480.5, 501, 30.0), '裙6': (342.5, 370, 28.8), '裙7': (465.5, 488, 26.5), '裙8': (565.5, 580, 26.8), '裙9': (567.5, 582, 26.0)}
_g = np.linspace(-math.pi / 2, math.pi / 2, 181); _G = .85 * np.sin(_g) + .15 * _g / (math.pi / 2); turn = lambda s: np.interp(s, _G, _g)          # 图上横着几成 → 绕到第几度：边上那一截匀开一点，转过来不会拉成丝


BEND = math.radians(58)
def around(a): b = np.abs(a); return np.sign(a) * np.where(b < BEND, np.sin(b), math.sin(BEND) - (b - BEND))          # 转开了以后，绕到第几度的布取图上横着几成：正对着的照原样，快到侧面就折回来取里头的。照原样取的话，侧面是边上那一个像素拉成的丝，敞开的下摆还空着一条缝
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
    """五件大的：身子照量好的一行行来，裙摆照轮廓。返回 (外壳, 从第几行往下是敞开的)。"""
    m, at = body('裙' + n); _, a, _ = drape.layer('裙' + n); y0 = lambda v: int((v - at[1]) * SC); T = np.array(q['trunk'], float); m = m.copy(); m[y0(q['open']) + 16:] |= a[y0(q['open']) + 16:] > .35          # 敞开以后连线头也算
    for P in (*q['arms'], *q.get('skip', ())): M_ = np.zeros(m.shape, np.uint8); cv2.fillPoly(M_, [((A(*P) - at) * SC).round().astype(np.int32)], 1); M_ = cv2.dilate(M_, np.ones((7, 7), np.uint8)); M_[y0(q['waist'] + 6):] = 0 if n in 'AD' else M_[y0(q['waist'] + 6):]; m &= ~(M_ > 0)
    low = np.nonzero(m.any(1))[0][-1] / SC + at[1] + 1; join_ = T[-1, 0]; y, L, R = hull(m, at, join_ + 3, low); wide = 1.2 * ss(q['open'] - 4, q['open'] + 8, y); L, R = L - wide, R + wide; e = ss(join_ + 3, join_ + 16, y); L, R = np.minimum(L, L * e + (1 - e) * (T[-1, 1] - (y - join_) * .9)), np.maximum(R, R * e + (1 - e) * (T[-1, 2] + (y - join_) * .9)); v = np.arange(T[0, 0], join_ + .1, .5); rows = np.r_[v, y]; l = np.r_[Pchip(T[:, 0], T[:, 1])(v), L]; r = np.r_[Pchip(T[:, 0], T[:, 2])(v), R]; l[len(v) - 6:], r[len(v) - 6:] = ni.gaussian_filter1d(l, 3, mode='nearest')[len(v) - 6:], ni.gaussian_filter1d(r, 3, mode='nearest')[len(v) - 6:]
    f = q['flat']; K = np.interp(rows, [T[0, 0], q['neck'], q['neck'] + 5, q['chest'], q['waist'], q['waist'] + 25, low], [.95, .72, .52, .66, .78, f, f]); return Env(rows, l, r, K), q['open']


def sheet(e, rows, cols):
    """外壳展开的一整片：rows 每一行从左边到右边 cols 个点，按绕过去的角度匀着分。返回 (展开图上的点, 三角)。"""
    s = np.interp(np.linspace(-math.pi / 2, math.pi / 2, cols), _g, _G); return np.stack([e.C(rows)[:, None] + s * e.Wd(rows)[:, None], np.broadcast_to(rows[:, None], (len(rows), cols))], -1).reshape(-1, 2), drape.tris(len(rows), cols)
def lines_of(a, b, c, fine, coarse): return np.unique(np.r_[np.linspace(a, b, max(int((b - a) / fine), 3) + 1), np.linspace(b, c, max(int((c - b) / coarse), 3) + 1)])


def lay(e, X, side, far, name, uv, much, bumps=(), hem=None, seed=0, rag=.035):
    """把展开的布绕到外壳上。X：展开图上的点；side：1 正面，-1 背面；uv：这一点的颜色在图上哪儿。返回台上的点。"""
    v = X[:, 1]; s = np.clip((X[:, 0] - e.C(v)) / e.Wd(v), -1, 1); a = turn(s); w = e.Wd(v) * far / p.F; r = e.K(v); c, al, at = drape.layer(name); H = _fold(name); edge = 1 - np.abs(s) ** 8; h = drape.pick(H, uv[:, 0], uv[:, 1], at) * much(v) * edge
    for bu, bv, br, bh in bumps: h = h + bh * np.exp(-((uv[:, 0] - bu) ** 2 + ((uv[:, 1] - bv) * 1.05) ** 2) / (br * br)) * edge
    if hem is not None: h = h + rag * ss(hem, hem + 60, v) * fbm(np.c_[X[:, 0] * .06 + seed, v * .025, np.full(len(v), side * 3.0)], 3 + seed, 2) * 2
    n = np.stack([np.sin(a), np.cos(a) / np.maximum(r, .2)], 1); n /= np.linalg.norm(n, axis=1)[:, None]; x = np.sin(a) * w + n[:, 0] * h; y = r * np.cos(a) * w + n[:, 1] * h; C = p.at(e.C(v), v, far); return C + np.stack([x * side, -y * side, 0 * x], 1) if side > 0 else C + np.stack([-x, y, 0 * x], 1)
def seam(e, front, eb, back, X, s, fro):
    """背面往侧面走，深浅慢慢换成正面的深浅：再往边上颜色也换成正面的了（换），接得上。"""
    v = X[:, 1]; o = np.ones(len(v))
    for t in (-1, 1):
        r = np.arange(e.v[0], e.v[-1], 1.0); f, b = (ni.gaussian_filter1d(np.mean([drape.pick(drape.lum(drape.layer(n)[0]), g.C(q) + z * d * g.Wd(q), q, drape.layer(n)[2]) for d in w_], 0), 4, mode='nearest') for n, g, z, q, w_ in ((front, e, 1, r, (-.45, -.2, .1, .3)), (back, eb, -t, fro(r), (.55, .68, .80)))); k_ = np.clip(f / np.maximum(b, .02), .30, 2.4); o *= 1 + (np.interp(v, r, k_) - 1) * ss(.35, .72, -t * s) * ss(1, .90, -t * s)
    return o
_F = {}
def _fold(n):
    if n not in _F: c, a, at = drape.layer(n); m = a > .55; _F[n] = drape.folds(drape.lum(c), a, FOLD, flow=5) * ss(0, 6, ni.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1])          # 碎边上不鼓，免得像化了的蜡
    return _F[n]


def front(e, X, far, n, much, bumps=(), hem=None, seed=0, rag=.015, push=0.0):
    """正面：绕好以后，每个点的颜色取图上那个镜头看过去正好对着的地方，停着的时候和图上分毫不差。返回 dict(点, 位, 边, 位2, 换)；边：到了轮廓边上是 0，那儿实不实听图上的；位2、换：转开了以后改取哪儿、换几成。"""
    U = X
    for _ in range(2): P = lay(e, X, 1, far, n, U, much, bumps, hem, seed, rag) + [0, push, 0]; U = p.seen(P)[:, :2]
    v = X[:, 1]; s = np.clip((X[:, 0] - e.C(v)) / e.Wd(v), -1, 1); a = turn(s); return dict(点=P, 位=U, 图=n, 边=1 - ss(.78, .92, np.abs(s)), 位2=np.c_[e.C(v) + around(a) * e.Wd(v), v], 换=ss(BEND - .20, BEND + .10, np.abs(a)))
def behind(P, n):
    """背面的点：停着的时候，正面盖得住的才露出来，不然远近一错开就从边上探出去。"""
    _, a, at = drape.layer(n); U = p.seen(P); return ss(.55, .9, drape.pick(ni.minimum_filter(a, 9), U[:, 0], U[:, 1], at))
def gown(n):
    """一件大裙子。返回 [dict(点, 面, 图=哪一层, 位=图上的位置, 深=深浅, 实=1 不听图上的透明, 边 露=停着的时候 0 听图上的、0 看不见（转开了都当 1）, 偏=朝镜头右手边挪几米, 照=0 图上看不见这一片, 图2 位2 换=转开了以后颜色改从哪儿取、换几成)…]：窄条、背面、正面、脖子顶、袖子；和它的外壳。"""
    q = SPEC[n]; far = q['far']; L = '裙' + n; e, free = shell(n, q); d = q['back']; eb, freeb = shell(d, SPEC[d]); T0, T1 = e.v[0], q['waist']; D0, D1 = eb.v[0], SPEC[d]['waist']; much = lambda v: (.40 + .60 * ss(T1 - 3, T1 + 14, v)) * (1 - .8 * ss(free + 60, free + 130, v)); rows = lines_of(T0, T1 + 8, e.v[-1], 2.0, 3.2); X, F = sheet(e, rows, 41 if n == 'A' else 33); v = X[:, 1]; s = np.clip((X[:, 0] - e.C(v)) / e.Wd(v), -1, 1); o = [ribbon(n, C, w, far, free) for C, w in q['wire']]
    # 背面：借来的那件，每一行对着横过来几成、从脖子到腰到底各对各的
    end = max(e.v[-1] - 14, T1 + 60); fro = lambda v: np.interp(v, [T0, T1, end], [D0, D1, eb.v[-1]]); f2 = np.interp(freeb, [D0, D1, eb.v[-1]], [T0, T1, end]); vd = fro(v); a = turn(s); b = np.abs(a); uv = np.c_[eb.C(vd) + around(a) * eb.Wd(vd), vd]; own = np.c_[e.C(v) - np.sign(a) * (math.sin(BEND) - (math.pi - b - BEND)) * e.Wd(v), v];          # 背面的边上接着正面折回来的那一截往里取
    P = lay(e, X, -1, far, '裙' + d, uv, much, (), f2, ord(n) + 7, .015)
    o.append(dict(点=P, 面=F, 图='裙' + d, 位=uv, 照=0, 深=seam(e, L, eb, '裙' + d, X, s, fro), 实=1 - ss(f2 - 5, f2 + 3, v), 露=behind(P, L), 图2=L, 位2=own, 换=ss(math.radians(44), math.radians(72), b))); o.append(dict(front(e, X, far, L, much, q['bust'], free, ord(n)), 面=F, 实=1 - ss(free - 5, free + 3, v)))
    # 脖子顶上封口
    a = np.linspace(0, 2 * math.pi, 25)[:-1]; w = e.Wd(T0) * far / p.F; C = p.at(e.C(T0), T0, far); R = [C + np.stack([np.cos(a) * w * r, np.sin(a) * w * r * e.k[0], 0 * a + z], 1) for r, z in ((1, 0), (.90, .012), (.45, .020))] + [C[None] + [0, 0, .022]]; V = np.vstack(R); i = np.arange(24); j = (i + 1) % 24; F = np.vstack([np.r_[np.c_[i + 24 * q_, j + 24 * q_, i + 24 * q_ + 24], np.c_[j + 24 * q_, j + 24 * q_ + 24, i + 24 * q_ + 24]] for q_ in (0, 1)] + [np.c_[i + 48, j + 48, np.full(24, 72)]]); o.append(dict(点=V, 面=F, 图=L, 位=np.c_[e.C(T0) + (V[:, 0] - C[0]) * p.F / far * .8, np.full(len(V), T0 + 2.2)], 实=1.0))
    for i, P in enumerate(q['arms']): o += puff(n, P, far, 1.6, .8, -.04 if i == 0 else .02)
    if n == 'A': o.insert(0, train())
    return o, e
def ribbon(n, C, w, far, free):
    """一根细东西：点都在当中那根线上，横着多宽由着色器朝着镜头撑开。"""
    C = A(*C); C = k.spline(C if len(C) > 2 else np.insert(C, 1, C.mean(0), 0), 6); m = len(C); U = np.stack([C + [-w, 0], C + [w, 0]], 1); return dict(点=np.repeat(p.at(C[:, 0], C[:, 1], far + .06), 2, 0), 面=drape.tris(m, 2), 图='裙' + n, 位=U.reshape(-1, 2), 偏=np.tile([-w, w], m) * far / p.F)
def puff(n, P, far, step, ratio, push):
    """一只袖子：P 圈出是哪一块，每一行照图上真有布的地方鼓成一圈。"""
    n = '裙' + n; _, a, at = drape.layer(n); P = A(*P); M_ = np.zeros(a.shape, np.uint8); cv2.fillPoly(M_, [((P - at) * SC).round().astype(np.int32)], 1); m = (cv2.dilate(M_, np.ones((5, 5), np.uint8)) > 0) & (a > .4); y = np.nonzero(m.sum(1) > 1)[0]; y = np.arange(y[0], y[-1] + 1); ok = m[y].any(1); lo, hi = (np.interp(y, y[ok], q[ok]) for q in (m[y].argmax(1) / SC + at[0], (m.shape[1] - m[y][:, ::-1].argmax(1)) / SC + at[0])); v = (y + .5) / SC + at[1]; lo, hi = ni.gaussian_filter1d(lo, 1.6, mode='nearest') - .5, ni.gaussian_filter1d(hi, 1.6, mode='nearest') + .5; end = np.sqrt(np.clip(np.minimum(v - v[0], v[-1] - v) / 1.5, .04, 1)); mid = (lo + hi) / 2; e = Env(v, mid - (mid - lo) * end, mid + (hi - mid) * end, np.full(len(v), ratio)); X, F = sheet(e, np.linspace(v[0], v[-1], max(int((v[-1] - v[0]) / step), 4) + 1), 13); much = lambda v: .8 + 0 * v; B = lay(e, X, -1, far, n, X, much) + [0, push, 0]
    v = X[:, 1]; return [dict(点=B, 面=F, 图=n, 位=np.c_[e.C(v) + around(turn(np.clip((X[:, 0] - e.C(v)) / e.Wd(v), -1, 1))) * e.Wd(v), v], 实=1.0, 照=0, 露=behind(B, n)), dict(front(e, X, far, n, much, push=push), 面=F, 实=1.0)]
def small(n):
    """后头一件小的：背面就是正面照镜子。"""
    v0, waist, far = SMALL[n]; m, at = body(n); _, a, _ = drape.layer(n); m = m | (a > .35); m[:int((v0 - at[1]) * SC)] = False; low = np.nonzero(m.any(1))[0][-1] / SC + at[1] + 1; free = waist + (low - waist) * .30; y, L, R = hull(m, at, v0 + .5, low, .05, 2.0); wide = .6 + .6 * ss(free - 2, free + 5, y); e = Env(y, L - wide, R + wide, np.interp(y, [v0, v0 + 6, waist, low], [.9, .55, .8, .8])); X, F = sheet(e, lines_of(y[0], waist, y[-1], 3.0, 4.5), 15); v = X[:, 1]; much = lambda v: .7 + 0 * v; U = np.c_[e.C(v) - around(turn(np.clip((X[:, 0] - e.C(v)) / e.Wd(v), -1, 1))) * e.Wd(v), v]; B = lay(e, X, -1, far, n, U, much, (), free, 1, .02); 实 = 1 - ss(free - 2, free + 3, v); return [dict(点=B, 面=F, 图=n, 位=U, 照=0, 实=实, 露=behind(B, n)), dict(front(e, X, far, n, much, (), free, 1, .02), 面=F, 实=实)], e


def train():
    """裙A 腰后拖出去的一大片黑纱：从腰往左后方淌下来，边上碎开。颜色和透明在“裙A纱”那一层。"""
    n, m = 46, 24; t = np.linspace(0, 1, n)[:, None]; s = np.linspace(0, 1, m); L = k.spline(A((448, 287), (427, 324), (404, 364), (385, 406), (369, 450), (360, 492)), 20); R = k.spline(A((462, 292), (459, 325), (454, 368), (451, 415), (450, 455), (450, 490)), 20); f = lambda C, t: np.stack([np.interp(t, np.linspace(0, 1, len(C)), C[:, i]) for i in (0, 1)], -1); E = f(L, t[:, 0])[:, None] * (1 - s[None, :, None]) + f(R, t[:, 0])[:, None] * s[None, :, None]; w = .010 + .030 * t; d = SPEC['A']['far'] + .20 + .75 * t * (1 - s) + .30 * t + w * np.sin(2 * math.pi * (s * 3.4 + .5 * fbm(np.stack([s * 3 + 0 * t, t * 1.5 + 0 * s, 0 * E[..., 0]], -1), 5, 2))); return dict(点=p.at(E[..., 0], E[..., 1], d).reshape(-1, 3), 面=drape.tris(n, m), 图='裙A纱', 位=E.reshape(-1, 2), 露=np.broadcast_to(ss(0, .08, s) * ss(1, .94, t), (n, m)).ravel())


# ---------- 线 ----------
def lines():
    """每件的吊线：{名: [(一串图上的点, 粗几毫米)…]}。"""
    o = {}; up = lambda P: (P, 5); o['A'] = [up([(473, 244.5), (473, 228), (472, 205), (470.5, 185), (469.5, 165), (469, 100), (468.3, 44), (465.5, -60)]), up([(474, 224), (476, 210), (478.5, 190), (480.5, 175), (482.5, 150), (484.5, 130), (487.5, 100), (492, 68), (497, 32), (505, -60)]), up([(473, 218), (474.5, 200), (476, 180), (478, 160), (479.3, 140), (483.5, 50), (488, -60)])]
    o['B'] = [up([(587.4, 308), (586.2, 280), (585.8, 240), (584.4, 200), (583, 150), (581.5, 80), (578, -60)]), up([(586.3, 260), (586.9, 240), (588, 200), (590.1, 150), (591.3, 110), (592.3, 60), (595, -60)])]; o['C'] = [up([(767.5, 328), (767.5, 261), (765, 240), (764, 200), (763.2, 150), (763.7, 70), (763.8, -60)]), up([(767.5, 261), (770, 235), (772, 195), (774, 150), (777, 90), (780, 50), (784, -60)]), up([(767.5, 261), (767.8, 150), (768, 80), (769.8, -60)])]; o['D'] = [up([(928, 328), (927, 300), (926.8, 252), (926, 205), (925, -60)]), up([(927, 300), (929.8, 256), (931, 210), (936, -60)]), up([(926.6, 296), (923.7, 246), (922, 200), (917, -60)])]; o['E'] = [up([(337, 392), (337.4, 370), (338, 340), (339, 250), (341, -60)])]
    return o


def taut(P): P = A(*P); t = np.unique(np.r_[np.linspace(P[0, 1], P[-1, 1], 24), P[:, 1]]); return np.stack([np.interp(t, P[::-1, 1], P[::-1, 0]), t], 1)          # 绷直的，一段一段
STAR = {'裙A': (473, 228, 1.0), '裙C': (767, 300, 1.25), '裙D': (926.3, 300, .7)}          # 吊钩上那颗星光：在图上哪儿、多大（wire.py 从图上取）
def build():
    """{名: dict(壳=[…], 线=[(点, 粗米)…], 轴=(x, y, z))}。"""
    o = {}; Ln = lines()
    for n, q in SPEC.items(): S, e = gown(n); far = q['far']; o['裙' + n] = dict(壳=S, 线=[(p.at(*taut(P).T, far), r * 1e-3) for P, r in Ln[n]], 轴=p.at(e.C(e.v[0]), e.v[0], far))
    for n, (v0, _, far) in SMALL.items(): S, e = small(n); u = e.C(v0); o[n] = dict(壳=S, 线=[(p.at(A(u, u - .6, u - 1.5), A(v0, (v0 - 80) / 2, -80), far), 2.5e-3)], 轴=p.at(u, v0, far))
    return o


if __name__ == '__main__':
    o = build(); os.makedirs(f'{p.WORK}/stage', exist_ok=True); Z = {}; tot = 0
    for n, q in o.items():
        Z[f'{n}|轴'] = q['轴']; c = 0
        for i, h in enumerate(q['壳']): m = len(h['点']); Z.update({f'{n}|{i}|{w}': np.asarray(h[w]) for w in ('点', '面', '图', '位')}); Z.update({f'{n}|{i}|图2': np.array(h.get('图2', h['图'])), f'{n}|{i}|位2': np.asarray(h.get('位2', h['位']))}); Z.update({f'{n}|{i}|{w}': np.broadcast_to(np.asarray(h.get(w, d), np.float32), (m,)) for w, d in (('深', 1), ('实', 0), ('边', 1), ('露', 1), ('偏', 0), ('换', 0))}); Z[f'{n}|{i}|照'] = np.array(h.get('照', 1)); c += len(h['面'])
        for i, (C, r) in enumerate(q['线']): Z[f'{n}|线{i}'], Z[f'{n}|线{i}|粗'] = C, np.array(r)
        tot += c; print(n, c, '面', end='；')
    np.savez(f'{p.WORK}/stage/裙.npz', **Z); print('共', tot)
