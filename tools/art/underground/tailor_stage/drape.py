"""幕布：照用户那张图上的轮廓和褶子鼓出来，是一整张真的面，能拉开合上。
褶子的深浅从图上来：图上越暗的地方陷得越深。一格格的网顺着幕布从上到下、从左到右走（s 横着几成，t 竖着几成），拉的时候每个点从“收着”走到“合上”。
图不进仓库：../../cutout/tailor/cut.py 抠好的一层层在 WORK/层.npz。
用法：drape.py          存 WORK/stage/幕.npz"""
import os, sys, numpy as np, cv2
from scipy import ndimage as ni
import plan as p, kit as k
from kit import ss, unit, fbm
A = p.A; SC = 2          # 抠好的层比图大几倍
TOP = -34.0          # 往画面上头多出去几行
BAND = ((1.6, .010), (3.2, .024), (6.5, .050), (13, .085), (26, .12), (52, .13))          # (多宽的褶子，两倍图上的像素, 鼓多高，米)
DARK = ((4.5, .030), (9, .075), (18, .12), (36, .14))
FOOT_INK = A((150, 540), (186.5, 540), (187, 560), (188.5, 569), (193, 572.4), (198, 571.6), (205, 575), (210, 581), (215, 592), (219, 603), (225, 614), (235, 620), (246, 625.5), (254, 630), (254, 640), (150, 640))          # 左边黑幕拖到白幕跟前的那一角：抠图的时候漏了，照图描的
_L = {}


def layer(n):
    """抠好的一层：(颜色 线性, 透明, 左上角在图上哪儿)。"""
    if not _L:
        Z = np.load(f'{p.WORK}/层.npz'); _L.update({n: Z[n] for n in Z.files}); im = cv2.imread(f'{p.WORK}/ref2.png')[..., ::-1]
        for m, keep in (('黑幕左', 1), ('白幕左', 0)):
            q = _L[m] = _L[m].copy(); x, y = (int(round(v * SC)) for v in _L[m + '_框'][:2]); M = np.zeros(q.shape[:2], np.uint8); cv2.fillPoly(M, [((FOOT_INK - _L[m + '_框'][:2]) * SC).round().astype(np.int32)], 1); h, w = q.shape[:2]; part = im[max(y, 0):y + h, max(x, 0):x + w]; M = M[max(-y, 0):, max(-x, 0):][:part.shape[0], :part.shape[1]] > 0; r = q[max(-y, 0):, max(-x, 0):][:part.shape[0], :part.shape[1]]
            if keep: r[M] = np.c_[part[M], np.full(M.sum(), 255)]
            else: r[M, 3] = 0
    q = _L[n].astype(np.float32) / 255; return np.where(q[..., :3] < .04045, q[..., :3] / 12.92, ((q[..., :3] + .055) / 1.055) ** 2.4), q[..., 3], _L[n + '_框'][:2]
def along(H, q, reach=9, step=2.0, wide=7.0):
    """顺着褶子的走向抹开：横着的明暗还在，顺着走的那些坑坑包包没了，布才不像砸扁的铁皮。q：拿来看走向的亮暗。"""
    q = ni.gaussian_filter(q, 1.6).astype(np.float32); gy, gx = np.gradient(q); J = lambda a: ni.gaussian_filter(a, wide); a, b, c = J(gx * gx), J(gx * gy), J(gy * gy); th = .5 * np.arctan2(2 * b, a - c) + np.pi / 2; dx, dy = np.cos(th).astype(np.float32), np.sin(th).astype(np.float32); y0, x0 = np.mgrid[:H.shape[0], :H.shape[1]].astype(np.float32); H = H.astype(np.float32); sm, w = H.copy(), 1.0; grab = lambda A_, x, y: cv2.remap(A_, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    for sgn in (-1, 1):
        x, y, ux, uy = x0.copy(), y0.copy(), dx * sgn, dy * sgn
        for i in range(reach): x, y = x + ux * step, y + uy * step; k_ = float(np.exp(-((i + 1) / (reach * .55)) ** 2)); sm += k_ * grab(H, x, y); w += k_; vx, vy = grab(dx, x, y), grab(dy, x, y); f = np.where(vx * ux + vy * uy < 0, -1, 1).astype(np.float32); ux, uy = vx * f, vy * f
    return sm / w
def bleed(c, a, keep=.9): i = ni.distance_transform_edt(a < keep, return_distances=False, return_indices=True); return c[tuple(i)]          # 边外头填上最近的布的颜色，边上不带别处的亮
def lum(c): return c @ np.array([.2126, .7152, .0722], np.float32)
def folds(Y, a, band=BAND, much=1.0, floor=.0012, calm=.7, flow=9):
    """亮暗 → 鼓多高（米）。Y：线性的亮，a：哪儿是布。边外头不算，免得边上翘起来。黑布上的亮只有几档，floor 垫高、calm 抹匀，不然满是疙瘩；flow：顺着褶子抹多远。"""
    w = (a > .5).astype(np.float32); q = np.log(np.maximum(Y, 0) + floor) * w; g = lambda s: ni.gaussian_filter(q, s) / np.maximum(ni.gaussian_filter(w, s), 1e-3); h = np.zeros_like(q); last = g(calm)
    for s, m in band: b = g(s); d = last - b; h += much * m * np.tanh(d / .34); last = b
    return along(h, np.where(w > 0, q, g(8.0)), flow) * w
def pick(B, u, v, at, order=1): return ni.map_coordinates(B, ((np.asarray(v) - at[1]) * SC - .5, (np.asarray(u) - at[0]) * SC - .5), order=order, mode='nearest')          # 按图上的坐标取


def edges(a, at, rows, hide, calm=9):
    """每一行布从第几列到第几列。hide：藏在前头东西后面的那一边（'左' '右'），抹平；露着的那边留着毛边。"""
    m = cv2.morphologyEx((a > .5).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))); n, l, st, _ = cv2.connectedComponentsWithStats(m); m = l == 1 + st[1:, 4].argmax(); ok = m.any(1); y = np.nonzero(ok)[0]; L, R = m[y].argmax(1), m.shape[1] - m[y][:, ::-1].argmax(1); o = []
    for q, side in ((L, '左'), (R, '右')): q = ni.gaussian_filter1d(q.astype(float), calm if side == hide else .8, mode='nearest'); o.append(np.interp(rows, (y + .5) / SC + at[1], q / SC + at[0]))
    lo = (y[0] + 6) / SC + at[1]; up = rows < lo          # 比抠出来的还高的几行：顺着上头那一截接着往上
    if up.any():
        j = np.searchsorted(rows, lo); i = min(j + 24, len(rows) - 1)
        for q in o: k_ = (q[i] - q[j]) / (rows[i] - rows[j]); q[up] = q[j] + k_ * .6 * (rows[up] - rows[j])
    return o


def cloth(name, hide, foot, cols, step=6.0, far=20.3, bulge=.35, much=1.0, down=626.0, land=(380, 610), top=TOP, src=None, wall=None, dark=False, back=None):
    """一幅幕布。hide：藏在前头东西后面的那一边；foot：地面在第几行那条线；far：上头离镜头几米；src：不用抠好的那层，另给 (颜色, 透明, 左上角)；wall：藏着的那一边一直到第几列（每一行一个数，或者一个数）；dark：黑布，细的褶子不要；back：底下离镜头几米（不给就落在地上）。返回 dict(点 (行, 列, 3), 图上的 (列, 行), s, t, 鼓)。"""
    c, a, at = src or layer(name); rows = np.arange(top, down + 9, step / SC); L, R = edges(a, at, rows, hide); L, R = (np.minimum(L, wall(rows) if callable(wall) else wall) if wall and hide == '左' else L), (np.maximum(R, wall(rows) if callable(wall) else wall) if wall and hide == '右' else R); lv = lambda E, v: np.interp(v, rows, E); s = np.linspace(0, 1, cols); n = int((down - top) / (step / SC)) + 1; t = np.linspace(0, 1, n)[:, None]; u1 = lv(L, down) + s * (lv(R, down) - lv(L, down)); v1 = np.interp(u1, foot[:, 0], foot[:, 1]); v = top + t * (v1 - top); w = top + t * (down - top); l, r = lv(L, w), lv(R, w); u = l + s * (r - l)
    f = p.depth(np.interp(np.clip(u, 156, 1189), foot[:, 0], foot[:, 1])); f = f if back is None else np.full_like(u, back); d = far + (f - far) * ss(*land, v); d = d - bulge * (1 - (2 * s - 1) ** 2) * (1 - .6 * ss(560, 626, v)); d = d + (.45 * ss(-.2, 1.1, (wall(v) + 16 - u) / 16 if hide == '左' else (u - wall(v) + 16) / 16) if callable(wall) else 0);          # 钻到前头那幅后面去的那一截往后让，不然会从前头那幅里戳出来
    H = folds(lum(bleed(c, a)), np.ones_like(a), DARK if dark else BAND, much, *((.004, 2.2) if dark else ())); h = pick(H, u, v, at); j = int(np.argmax((v > at[1] + 1).all(1))); h = np.where(np.arange(n)[:, None] < j, h[j:j + 14].mean(0), h); h = h * (1 - .75 * ss(612, 626, w))          # 抠出来的上沿再往上：褶子接着往上走；贴着地的一截收平
    return dict(P=p.at(u, v, d - h), uv=np.stack([u, v], -1), s=np.broadcast_to(s, u.shape).copy(), t=np.broadcast_to(t, u.shape).copy(), h=h)


def tris(n, m): i = np.arange(n - 1)[:, None] * m + np.arange(m - 1); i = i.ravel(); return np.r_[np.c_[i, i + m, i + 1], np.c_[i + 1, i + m, i + m + 1]]          # 面朝镜头
def normals(P):
    a, b = np.gradient(P, axis=1), np.gradient(P, axis=0); n = np.cross(b, a); n = unit(n); return np.where((n[..., 1] > 0)[..., None], -n, n)


# ---------- 台口上头搭下来的几兜 ----------
SWAG = {
    '左': dict(小=[(226, 74), (250, 60), (271, 50), (270, 66), (266, 84), (258, 98), (248, 102), (238, 97), (230, 86)], 垂=[(275, 46), (302, 38), (304, 56), (300, 72), (294, 82), (287, 96), (283, 102), (278, 88), (275, 66)], 大=[(302, 38), (322, 28), (346, 11), (372, -4), (463, -4), (447, 19), (431, 38), (416, 54), (401, 63), (386, 76), (366, 83), (345, 83), (330, 76), (316, 62), (306, 50)]),
    '右': dict(小=[(1072, 47), (1090, 55), (1116, 72), (1113, 84), (1104, 98), (1092, 103), (1081, 97), (1075, 82), (1071, 62)], 垂=[(1038, 38), (1069, 46), (1068, 62), (1063, 86), (1056, 109), (1050, 92), (1044, 78), (1039, 58)], 大=[(885, -4), (977, -4), (1003, 12), (1022, 27), (1042, 38), (1038, 52), (1030, 70), (1018, 88), (1005, 101), (994, 95), (984, 93), (964, 88), (949, 79), (934, 69), (921, 56), (914, 41), (904, 26), (896, 13)]),
}
def flap(name, poly, far, step=2.6, belly=.22, much=.8, grow=.8, up=0.0):
    """一兜挂着的布：轮廓照图描，当中鼓、边上收。far：离镜头几米；up：顶上再往上接几行。返回 (点, 三角, 图上的位置)。"""
    import triangle
    c, a, at = layer(name); E = np.asarray(poly, float); E = np.vstack([E, E[:1]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(E, axis=0).T))]; q = np.arange(0, s[-1] - step * .5, step); E = np.stack([np.interp(q, s, E[:, i]) for i in (0, 1)], 1); m = E.mean(0); E = E + (E - m) / np.maximum(np.linalg.norm(E - m, axis=1), 1)[:, None] * grow; i = np.arange(len(E)); T = triangle.triangulate(dict(vertices=E, segments=np.c_[i, (i + 1) % len(E)]), f'pq28a{step * step * .6:.2f}'); V, G = T['vertices'], T['triangles']
    x0, y0 = E.min(0) - 6; w, h = (E.max(0) - E.min(0) + 12).astype(int) * SC; M = np.zeros((h, w), np.uint8); cv2.fillPoly(M, [((E - [x0, y0]) * SC).round().astype(np.int32)], 1); D = ni.distance_transform_edt(np.pad(M, 1))[1:-1, 1:-1] / SC; r = np.minimum(pick(D, V[:, 0], V[:, 1], (x0, y0)) / (.45 * D.max() + 1e-6), 1); H = folds(lum(bleed(c, a)), np.ones_like(a), DARK, much, .004, 2.2); d = far - belly * np.sqrt(np.clip(1 - (1 - r) ** 2, 0, 1)) - pick(H, V[:, 0], V[:, 1], at) * ss(0, .25, r); X = p.at(V[:, 0], V[:, 1], d); n = np.cross(X[G[:, 1]] - X[G[:, 0]], X[G[:, 2]] - X[G[:, 0]]); G = np.where((n[:, 1] > 0)[:, None], G[:, ::-1], G); return X, G, V


def house(side):
    """台口两边的黑幕：顶上藏在几兜后头，绑带那儿收拢，再一直拖到地上。"""
    n = f'黑幕{side}'; c, a, at = layer(n); Q = SWAG[side]; m = np.zeros(a.shape, np.uint8); [cv2.fillPoly(m, [((A(*q) - at) * SC).round().astype(np.int32)], 1) for q in Q.values()]; m = cv2.dilate(m, np.ones((7, 7), np.uint8)) > 0          # 被几兜挡着的地方没有图：拿底下露出来的那一行接着往上
    b = a * ~m; C2, A2 = c.copy(), b.copy()
    for j in range(a.shape[1]):
        v = np.nonzero(m[:, j])[0]
        if len(v) and v[-1] + 3 < a.shape[0] and b[min(v[-1] + 6, a.shape[0] - 1), j] > .5: e = v[-1] + 4; src = e + np.abs((np.arange(e) - e) % 180 - 90) // 2; C2[:e, j] = c[np.minimum(src, a.shape[0] - 1), j]; A2[:e, j] = 1
    C2 = bleed(C2, A2); _L[n + '补'] = (np.dstack([np.where(C2 < .0031308, C2 * 12.92, 1.055 * np.maximum(C2, 1e-9) ** (1 / 2.4) - .055), np.ones_like(A2)]) * 255 + .5).astype(np.uint8); _L[n + '补_框'] = _L[n + '_框']; return C2, A2, at


# ---------- 没有图可照的几幅：直直垂下来，一道道褶 ----------
def hang(x0, x1, z0, z1, y, cols, rows, pleat=.55, deep=.12, seed=0, flare=.0, wave=.0):
    """一幅垂着的幕：从横 x0 到 x1，挂在纵深 y 上。pleat：隔几米一道褶。返回 (行, 列, 3)。"""
    s = np.linspace(0, 1, cols); t = np.linspace(0, 1, rows)[:, None]; x = x0 + s * (x1 - x0); O = np.zeros((rows, cols)); q = np.stack([x[None] * 1.1 + O, t * 2.2 + O, O + seed], -1); f = x[None] / pleat + .55 * fbm(q * [1, .35, 1], seed + 1, 2) * 2; w = deep * (1 + flare * t) * (.75 + .6 * fbm(q * [2.1, .8, 1] + 7, seed + 2, 2)); Y = w * (np.sin(2 * np.pi * f) + .30 * np.sin(4 * np.pi * f + 1.0) + .22 * np.sin(6.6 * np.pi * f)); return np.stack([x[None] + O + .35 * w * np.cos(2 * np.pi * f) + wave * t ** 2 * np.sin(x[None] * .8 + seed), y - Y, z1 + t * (z0 - z1) + O], -1)
def closed(q, side, y=4.35, top=11.9):
    """白幕拉上以后的样子：从台口外头一直到台中央，直直垂到地。和 cloth 的网格一一对应。"""
    n, m = q['s'].shape; o = -9.3 if side == '左' else 9.3; e = .12 if side == '左' else -.12; P = hang(min(o, e), max(o, e), .015, top, y if side == '左' else y + .10, m, n, .56, .115, 3 if side == '左' else 8, .35); return P
AIR = A((-60, 611.5), (1404, 611.5))          # 灰幕的底边在第几行：悬着，没有拖到地
CURTAINS = {          # 藏在哪一边、脚下那条线、几列、上头离镜头几米、鼓多少、褶子多深
    '白幕左': ('左', p.FOOT, 104, 20.3, .35, 1.0), '白幕右': ('右', p.FOOT_R, 140, 20.3, .35, 1.0), '后幕左': ('左', AIR, 104, 22.6, .35, .9)}
BEHIND = [(1052, 380), (1045, 392), (1042, 410), (1042, 430), (1043, 460), (1049, 495), (1056, 530), (1063, 556), (1070, 574), (1086, 588), (1112, 588), (1112, 480), (1100, 430), (1084, 390)]          # 右边白幕后头垂着的一幅灰纱，照图描的
def build():
    """{名: dict(P 网格, uv 图上的位置, 层 哪一层图, 合 拉上的样子)}，和几兜 {名: (点, 三角, 图上的位置, 层)}。"""
    o, f = {}, {}; r = np.arange(TOP, 640.0, 1.0); side = lambda n, hide, i: edges(*layer(n)[1:], r, hide)[i]; ink = {'左': ni.gaussian_filter1d(side('黑幕左', '左', 1), 3) - 16, '右': ni.gaussian_filter1d(side('黑幕右', '右', 0), 3) + 16}; pale = ni.gaussian_filter1d(side('白幕左', '左', 1), 3) - 16; behind = {'白幕左': ink['左'], '白幕右': ink['右'], '后幕左': pale}          # 藏着的那一边：伸到前头那幅的边后面
    for n, (hide, foot, cols, far, bulge, much) in CURTAINS.items(): q = cloth(n, hide, foot, cols, far=far, bulge=bulge, much=much, wall=lambda v, n=n: np.interp(v, r, behind[n]), **(dict(down=611.5, back=22.9) if n == '后幕左' else {})); o[n] = dict(P=q['P'], uv=q['uv'], 层=n, **({'合': closed(q, n[-1])} if n[0] == '白' else {}))
    for s, foot, w in (('左', p.FOOT, 128), ('右', p.FOOT_R, 1216)):
        src = house(s); q = cloth(f'黑幕{s}', s, foot, 118, far=19.2, bulge=.45, much=1.0, src=src, wall=w, dark=True); o[f'黑幕{s}'] = dict(P=q['P'], uv=q['uv'], 层=f'黑幕{s}补')
        for k_, P in SWAG[s].items(): f[f'兜_{s}{k_}'] = (*flap(f'黑幕{s}', P, 18.55 if k_ == '大' else 18.45), f'黑幕{s}')
        o[f'顶幕{s}'] = dict(P=(lambda P: P if s == '左' else P[:, ::-1] * [-1, 1, 1])(hang(-9.6, -7.0, 7.4, 12.4, 3.75, 32, 24, .5, .13, 11)), uv=None, 层=None)          # 拱肋后头垫的一层黑布
        o[f'侧幕{s}'] = dict(P=(lambda P: P if s == '左' else P[:, ::-1] * [-1, 1, 1])(hang(-11.6, -8.85, 0, 12.4, 7.0, 40, 34, .62, .16, 21, .5)), uv=None, 层=None)          # 白幕后头再一层
    f['兜_右后'] = (*flap('后幕右', BEHIND, 22.6, step=4.5, belly=.10, much=.5), '后幕右'); f['兜_左塔'] = (*flap('台口左', [(43, -14), (106, -14), (105, 14), (101, 38), (96, 58), (90, 72), (82, 76), (74, 72), (66, 60), (57, 44), (49, 24)], 17.9, belly=.18), '台口左'); f['兜_右塔'] = (*flap('台口右', [(1301, -14), (1238, -14), (1239, 14), (1243, 38), (1248, 58), (1254, 72), (1262, 76), (1270, 72), (1278, 60), (1287, 44), (1295, 24)], 17.9, belly=.18), '台口右'); return o, f


if __name__ == '__main__':
    o, f = build(); os.makedirs(f'{p.WORK}/stage', exist_ok=True); Z = {}
    for n, q in o.items():
        Z[f'{n}|P'] = q['P']; Z[f'{n}|层'] = np.array(q['层'] or ''); print(n, q['P'].shape[:2], 2 * (q['P'].shape[0] - 1) * (q['P'].shape[1] - 1), end='；')
        if q['uv'] is not None: Z[f'{n}|uv'] = q['uv']
        if '合' in q: Z[f'{n}|合'] = q['合']
    for n, (V, F, uv, l) in f.items(): Z[f'{n}|点'], Z[f'{n}|面'], Z[f'{n}|uv'], Z[f'{n}|层'] = V, F, uv, np.array(l); print(n, len(F), end='；')
    np.savez(f'{p.WORK}/stage/幕.npz', **Z)
