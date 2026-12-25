"""头顶的八音盒和弦轮。盒身、挂坠、蜡凌照用户图上的轮廓描下来，按各自的远近鼓出厚度，颜色也从图上取；弦轮要转，是单独搭的一只。
用法：box.py          存 WORK/stage/盒.npz"""
import math, os, sys, numpy as np, cv2
from scipy import ndimage as ni
import plan as p, kit as k, drape
from kit import M, ss, unit, fbm, lathe, grid
from plan import rod
from onto import to_srgb, to_lin
from light import LUM
A = p.A; TAU = 2 * math.pi; PX = 1 / p.F          # 离镜头一米远的地方，图上一个像素是几米
# 盒身：八面、一头粗一头细，照图上三条棱的六个端点反推的；弦轮：照图上那只椭圆反推的
C0, AX, R, HALF, TAPER, ROLL, SIDES = p.at(657.8, 120.8, 20.7), unit(A(.909, -.378, .178)), .816, .625, .071, 2.556, 8
WC, WA, WR = p.at(724.7, 81.9, 19.9), A(math.sin(.67), -math.cos(.67), 0), .823; WS = A(math.cos(.67), math.sin(.67), 0)          # 轮心、轮轴朝哪、半径；轮面上横着的方向
UP = unit(A(0, 0, 1) - AX[2] * AX); SIDE = np.cross(UP, AX)
OUT = [[(741, 0), (775, 0), (775, 119), (756, 119)], [(655, 0), (683, 0), (683, 57), (655, 60)], [(586, 0), (703, 0), (703, 13), (690, 34), (640, 66), (612, 84), (586, 90)], [(722, 0), (742, 0), (742, 30), (722, 26)]]          # 不要的：轮圈外头的小枝、吊线、飘着的碎点
MORE = [[(631.2, 69.5), (633.4, 69.5), (634.8, 75), (637, 79), (636.2, 81.6), (634.8, 82.2), (634.6, 85), (629.2, 87), (629, 82.2), (625.8, 81.7), (625.2, 79.4), (629, 75.6)], [(664.9, 39.5), (668.1, 39.5), (668.3, 45), (667.7, 50), (668.8, 51.8), (667.5, 53.2), (668, 60), (669, 64), (668.6, 68), (665.2, 69.5), (665.2, 58), (664.5, 53.2), (663, 51.6), (664.7, 50), (664, 44)], [(606.2, 98.5), (606.8, 95.3), (640, 79.3), (668.5, 66), (669.5, 70)]]          # 抠图漏掉的：挂钩底下的银钟、盒顶上的小尖、盒顶那条亮边


def prism(shrink=1.0):
    """盒身那个八面的筒：(点, 三角)，封了口。"""
    a = ROLL + TAU * np.arange(SIDES) / SIDES; r = SIDE * np.cos(a)[:, None] + UP * np.sin(a)[:, None]; V = np.vstack([C0 + r * R * shrink * (1 - TAPER) - AX * HALF * shrink, C0 + r * R * shrink * (1 + TAPER) + AX * HALF * shrink, [C0 - AX * HALF * shrink], [C0 + AX * HALF * shrink]]); i = np.arange(SIDES); j = (i + 1) % SIDES; F = np.vstack([np.c_[i, j, j + SIDES], np.c_[i, j + SIDES, i + SIDES], np.c_[j, i, i * 0 + 2 * SIDES], np.c_[i + SIDES, j + SIDES, i * 0 + 2 * SIDES + 1]]); return V, k.outward(V, F)
def art():
    """抠好的那一层里不动的部分：(颜色 线性, 哪儿有东西, 左上角)。"""
    c, a, at = drape.layer('盒'); x0, y0 = (int(round(q * 2)) for q in at); bg = drape.layer('厅'); x, y = (int(round((at[i] - bg[2][i]) * 2)) for i in (0, 1)); h, w = a.shape; m = a > .5; bg = bg[0][max(y, 0):y + h, x:x + w]; m[:h - len(bg)] &= True; d = np.ones((h, w), np.float32); d[:len(bg)] = np.abs(to_srgb(c[:len(bg)]) - to_srgb(bg)).max(2); m &= ni.gaussian_filter(d, .8) > .042          # 和后厅一个颜色的不是它
    u, v = at[0] + (np.arange(w) + .5) / 2, at[1] + (np.arange(h) + .5) / 2; D = p.at(u[None], v[:, None], 1.0) - p.CAM; Q = p.CAM + D * (((WC - p.CAM) @ WA) / (D @ WA))[..., None]; rho = np.linalg.norm(Q - WC, axis=-1) / WR; poly = lambda q: cv2.fillPoly(np.zeros((h, w), np.uint8), [((A(*q) - at) * 2).round().astype(np.int32)], 1) > 0
    m &= rho > 1.07
    for q in OUT: m &= ~poly(q)
    im = cv2.imread(f'{p.WORK}/ref2.png')[y0:y0 + h, x0:x0 + w, ::-1] / np.float32(255); more = np.zeros_like(m); [np.logical_or(more, poly(q), more) for q in MORE]; more[len(im):] = False; c = c.copy(); g = more[:len(im)]; c[:len(im)][g] = to_lin(im[g]); m |= more
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))); n, l, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); m = np.isin(l, 1 + np.nonzero(st[1:, 4] > 60)[0]); n, l, st, _ = cv2.connectedComponentsWithStats((~m).astype(np.uint8), connectivity=4); m |= np.isin(l, 1 + np.nonzero(st[1:, 4] < 60)[0]); had = m.copy()          # 碎点不要，小洞补上
    V, _ = prism(); hull = lambda q: cv2.fillConvexPoly(np.zeros((h, w), np.uint8), cv2.convexHull(((q - at) * 2).round().astype(np.int32)), 1) > 0; body = hull(p.seen(V)[:, :2]); m |= ni.binary_erosion(body, iterations=9)          # 盒身当中暗得和后厅分不开的几块补实
    end = ni.binary_dilation(hull(p.seen(V[SIDES:2 * SIDES])[:, :2]), iterations=3); m |= end; hole = end & (rho < 1.09); c = c.copy()          # 透过弦轮看见的盒口：圈和辐条抹掉，只剩后头的暗木头
    y = cv2.morphologyEx(np.where(m, c @ LUM, 0).astype(np.float32), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); y = np.minimum(ni.gaussian_filter(y, 2.0), .02) + .0012; e = np.maximum(ni.gaussian_filter(hole.astype(np.float32), 1.2), hole)[..., None]; c = c * (1 - e) + e * y[..., None] * A(1.0, .97, 1.02); return drape.bleed(c.astype(np.float32), ((m & had) | hole | ni.binary_erosion(body, iterations=9)).astype(np.float32)), m, at, body


def skin():
    """把补过的那一层记进 drape，配颜色的时候和幕布一样取。"""
    if '盒补' not in drape._L: c, m, at, _ = art(); c = drape.bleed(c, m.astype(np.float32)); drape._L['盒补'] = (np.dstack([to_srgb(c), m]) * 255 + .5).clip(0, 255).astype(np.uint8); drape._L['盒补_框'] = drape._L['盒_框']


def puff(m):
    """一片剪影 → 每一点鼓多厚（像素）：细的地方圆成一根，宽的地方当中厚。"""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    n = m.sum(); I = np.full(m.shape, -1); I[m] = np.arange(n); y, x = np.nonzero(m); r, c = [], []
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)): q = np.pad(I, 1, constant_values=-1)[y + 1 + dy, x + 1 + dx]; k_ = q >= 0; r.append(np.nonzero(k_)[0]); c.append(q[k_])
    r, c = np.concatenate(r), np.concatenate(c); L = sp.csc_matrix((np.r_[np.full(n, 4.0), np.full(len(r), -1.0)], (np.r_[np.arange(n), r], np.r_[np.arange(n), c])), (n, n)); o = np.zeros(m.shape, np.float32); o[m] = np.sqrt(np.maximum(2 * sl.spsolve(L, np.ones(n)), 0)); return o
def rings(m, step=2.4):
    """剪影的边 → 一圈圈线（两倍图上的像素），洞在里头的另放。"""
    q = cv2.GaussianBlur(np.pad(m, 2).astype(np.float32), (0, 0), .9); big = cv2.resize((q * 255).astype(np.uint8), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC) > 118; C, H = cv2.findContours(big.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); o = []
    for q, h in zip(C, H[0] if H is not None else []):
        q = (q[:, 0].astype(float) + .5) / 3 - 2; s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([q, q[:1]]), axis=0).T))]
        if s[-1] > 9: n = max(int(s[-1] / step), 5); e = np.arange(n) * s[-1] / n; Q = np.vstack([q, q[:1]]); o.append((np.stack([np.interp(e, s, Q[:, i]) for i in (0, 1)], 1), h[3] >= 0))
    return o
def sheet():
    """不动的那些件：一张照剪影裁的网，前面鼓出来，后面也鼓出来。返回 (点, 三角, 图上的位置)。"""
    import triangle
    from onto import draw
    c, m, at, body = art(); box = (at[0], at[1], at[0] + m.shape[1] / 2, at[1] + m.shape[0] / 2); V, F = prism(); _, d = draw(V, F, np.zeros((len(V), 1), np.float32), box); hit = d < 60; t = puff(m & ~hit) / 2; i = ni.distance_transform_edt(~hit, return_distances=False, return_indices=True); u = at[0] + (np.arange(m.shape[1]) + .5) / 2; base = np.where(hit, d, d[tuple(i)]); base = np.where(hit, base, ni.gaussian_filter(base, 4)); go = ss(698, 722, u)[None] * ~hit; go = ni.gaussian_filter(go.astype(float), 3); base = base + (20.0 - base) * go
    P, E, X, n = [], [], [], 0
    for q, hole in rings(m):
        P.append(q); a = np.arange(len(q)); E.append(np.c_[a, (a + 1) % len(q)] + n); n += len(q)
        if hole: T = triangle.triangulate(dict(vertices=q, segments=np.c_[a, (a + 1) % len(q)]), 'p'); g = T['vertices'][T['triangles']]; X.append(g.mean(1)[np.argmax(np.abs(np.cross(np.c_[g[:, 1] - g[:, 0], g[:, 0, 0] * 0], np.c_[g[:, 2] - g[:, 0], g[:, 0, 0] * 0])[:, 2]))])
    T = triangle.triangulate(dict(vertices=np.vstack(P), segments=np.vstack(E), **({'holes': np.array(X)} if X else {})), 'pq24a9'); q, G = T['vertices'], T['triangles']; get = lambda B, o=1: ni.map_coordinates(B.astype(np.float32), (q[:, 1] - .5, q[:, 0] - .5), order=o, mode='nearest'); uv = q / 2 + at; D, t_ = get(base), get(t); edge = np.zeros(len(q), bool); edge[T['vertex_markers'][:, 0] > 0] = True; t_ = np.where(edge, 0, np.minimum(t_, 7.0)); f = p.at(uv[:, 0], uv[:, 1], D - t_ * D * PX); b = p.at(uv[:, 0], uv[:, 1], D + t_ * D * PX + .004); back = G[~get(hit, 0)[G].astype(bool).all(1)]; e = np.cross(f[G[:, 1]] - f[G[:, 0]], f[G[:, 2]] - f[G[:, 0]]); G = np.where((e[:, 1] > 0)[:, None], G[:, ::-1], G); e = np.cross(b[back[:, 1]] - b[back[:, 0]], b[back[:, 2]] - b[back[:, 0]]); back = np.where((e[:, 1] < 0)[:, None], back[:, ::-1], back); return np.vstack([f, b]), np.vstack([G, back + len(f)]), np.vstack([uv, uv]), len(G)


# ---------- 弦轮 ----------
def on(r, a, z=0.0): r, a, z = np.broadcast_arrays(*(np.asarray(q, float) for q in (r, a, z))); return (WS * (np.cos(a) * r)[..., None] + A(0, 0, 1) * (np.sin(a) * r)[..., None] + WA * z[..., None]) * WR          # 轮面上的极坐标 → 离轮心多远
def wheel():
    """弦轮：一圈两道棱的箍，九根枯枝一样的辐条，到了边上分叉；当中一只叠了几层的轮毂，箍里头三朵泪滴，外沿几根小刺。"""
    g = M(); shut = lambda m: (lambda q: M().add(q[0], k.outward(q[0], q[1])))(m.tris()); a = np.linspace(0, TAU, 73); prof = [(.930, -.040), (.955, -.062), (.985, -.050), (1.01, -.064), (1.045, -.052), (1.064, -.015), (1.045, .010), (1.064, .034), (1.040, .066), (1.005, .074), (.985, .056), (.955, .070), (.930, .045), (.944, .004)]; X = np.stack([on(r * (1 + .006 * np.sin(5 * a + 9 * z)), a, z) for r, z in prof + prof[:1]]); g.put(shut(grid(X))); rg = k.rng(5)
    for i in range(9):
        b = TAU * i / 9 + .15; w = rg.uniform(-.05, .05); s = 1 if i % 2 else -1; f = b + s * .05
        if i % 3 == 1:          # 一对细的，从轮毂一起走，到边上分开
            for t in (-1, 1): r = np.linspace(.14, .96, 12); g.put(rod(on(r, f + t * (.02 + .16 * ((r - .14) / .82) ** 2) + w * np.sin(r * 6), .02 * t), np.linspace(.019, .013, 12), 6))
        else:
            r = np.linspace(.14, .62, 9); q = f + s * .10 * np.sin((r - .14) * 5) + w; g.put(rod(on(r, q, .03 * np.sin(r * 5)), np.linspace(.031, .020, 9), 6))
            for t in (-1, 1): e = np.linspace(0, 1, 9); g.put(rod(on(.60 + .37 * e, q[-1] + t * (.20 * e ** 1.2), .03 * np.sin(3.1) + .02 * t * np.sin(np.pi * e)), np.linspace(.019, .015, 9), 6))
            e = np.linspace(0, 1, 9); g.put(rod(on(.62 + .16 * np.sin(e * 2.2), q[-1] - s * .42 * e ** 1.4), np.linspace(.014, .005, 9), 5))          # 半道伸出来的一根卷须
    for b, l, w in ((-1.22, .27, .115), (.62, .17, .070), (2.75, .19, .080)):          # 泪滴：尖朝着轮毂，肚子坐在箍上
        t = np.linspace(0, TAU, 21); y = (1 - np.cos(t)) / 2; x = w * np.sin(t) * (1 - y) ** .55; g.put(rod(on(np.hypot(.95 - l * y, x), b + np.arctan2(x, .95 - l * y), .01), .013, 6)); g.put(shut(grid(np.stack([on(np.hypot(.93 - l * .42 + d * l * .30, d2), b + np.arctan2(d2, .93 - l * .42 + d * l * .30), z) for d, d2, z in [(np.cos(t) * q, w * .40 * np.sin(t) * q, zz) for q, zz in ((.02, -.035), (.6, -.028), (1.0, -.004), (.6, .020), (.02, .028))]]))))
    for r0, z0, h in ((.19, -.05, .05), (.145, .03, .07), (.085, .10, .07)): g.put(shut(grid(np.stack([on(q * (1 + .05 * np.cos(6 * a[::3])), a[::3], z) for q, z in ((.002, z0 - h), (r0 * .85, z0 - h), (r0, z0 - h * .5), (r0, z0 + h * .3), (r0 * .8, z0 + h * .7), (.002, z0 + h * .8))]))))
    for b in (.35, .55, .95, 1.25, 2.5, 4.1, 5.6, 5.8): e = np.linspace(0, 1, 7); g.put(rod(on(1.04 + rg.uniform(.10, .18) * e, b + .14 * e ** 2 * (1 if b < 2 else -1)), np.linspace(.017, .003, 7), 5))
    return g
def axle():
    """盒口伸出来、一直接到轮毂的那截音筒的头：一圈圈往里收，黑的。"""
    E = C0 + AX * HALF * .92; d = WC - E; L = np.linalg.norm(d); d = d / L; a = unit(np.cross(d, A(0, 0, 1))); b = np.cross(a, d); return M().put(lathe([(.02, -.02), (.50, -.02), (.50, .08), (.46, .11), (.46, .20), (.49, .23), (.49, .29), (.40, .34), (.37, .44), (.24, .50), (.21, .60), (.12, .68), (.10, 1.0), (.02, 1.0)], 24), lambda V: E + a * V[..., :1] + b * V[..., 1:2] + d * V[..., 2:] * L)
def ropes():
    """吊着八音盒和弦轮的线，和从蜡尖一直落到台面的那一根。[(两头, 粗米)]。"""
    q = lambda u0, v0, d0, u1, v1, d1: np.array([p.at(u0, v0, d0), p.at(u1, v1, d1)]); r = [(q(607.8, 87, 21.1, 672, -60, 21.0), .009), (q(632.3, 70, 20.8, 644.4, -60, 20.8), .010), (q(632.6, 67, 20.8, 638.5, -60, 20.8), .008), (q(691.5, 37, 20.2, 698, -60, 20.0), .010), (q(711.3, 14, 19.9, 710.6, -60, 19.9), .010), (q(715, 14, 19.9, 716, -60, 19.9), .010)]; Z = p.at(700.5, 312, 20.2); return r + [(np.array([Z, Z * [1, 1, 0] + [0, 0, .01]]), .007)]


if __name__ == '__main__':
    V, F, uv, front = sheet(); W, G = prism(.97); Q = M().add(W, G); Q.put(axle()); o = {'轮_圈': M().put(wheel(), lambda V: V + WC), '件_盒芯': Q}; k.save(f'{p.WORK}/stage/盒.npz', o); np.savez(f'{p.WORK}/stage/盒皮.npz', 点=V, 面=F, 位=uv, 前=front); print('皮', len(F))
