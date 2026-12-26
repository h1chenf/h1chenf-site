"""头顶的八音盒和弦轮。盒身、挂坠、蜡凌照用户图上的轮廓描下来，按各自的远近鼓出厚度，颜色也从图上取；弦轮要转，照图另描一张，立在自己的轮面上。
用法：box.py          存 WORK/stage/盒.npz（盒里头的暗芯）、盒皮.npz（盒和轮照图描的）"""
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
THORN = [[(732, 20), (741, 20), (741, 42), (732, 42)], [(744, 36), (757, 36), (757, 61), (749, 61)]]          # 圈外头的两根小刺
MORE = [[(631.2, 69.5), (633.4, 69.5), (634.8, 75), (637, 79), (636.2, 81.6), (634.8, 82.2), (634.6, 85), (629.2, 87), (629, 82.2), (625.8, 81.7), (625.2, 79.4), (629, 75.6)], [(664.9, 39.5), (668.1, 39.5), (668.3, 45), (667.7, 50), (668.8, 51.8), (667.5, 53.2), (668, 60), (669, 64), (668.6, 68), (665.2, 69.5), (665.2, 58), (664.5, 53.2), (663, 51.6), (664.7, 50), (664, 44)], [(606.2, 98.5), (606.8, 95.3), (640, 79.3), (668.5, 66), (669.5, 70)]]          # 抠图漏掉的：挂钩底下的银钟、盒顶上的小尖、盒顶那条亮边
RIM = 1.17          # 离轮心几成以内算弦轮的：图上那圈箍不是正圆，有一边探出去一点
CRUMBS = [[(722, 176), (731, 176), (731, 186), (722, 186)], [(605, 172), (613, 172), (613, 181), (605, 181)], [(604, 130), (612, 130), (612, 140), (604, 140)]]          # 也是抠漏的，太小，只从后厅的墙上抹掉


def prism(shrink=1.0):
    """盒身那个八面的筒：(点, 三角)，封了口。"""
    a = ROLL + TAU * np.arange(SIDES) / SIDES; r = SIDE * np.cos(a)[:, None] + UP * np.sin(a)[:, None]; V = np.vstack([C0 + r * R * shrink * (1 - TAPER) - AX * HALF * shrink, C0 + r * R * shrink * (1 + TAPER) + AX * HALF * shrink, [C0 - AX * HALF * shrink], [C0 + AX * HALF * shrink]]); i = np.arange(SIDES); j = (i + 1) % SIDES; F = np.vstack([np.c_[i, j, j + SIDES], np.c_[i, j + SIDES, i + SIDES], np.c_[j, i, i * 0 + 2 * SIDES], np.c_[i + SIDES, j + SIDES, i * 0 + 2 * SIDES + 1]]); return V, k.outward(V, F)
def face(h, w, at):
    """两倍图上每个像素落在轮面上的哪儿：(离轮心几成, 离镜头几米)。"""
    u, v = at[0] + (np.arange(w) + .5) / 2, at[1] + (np.arange(h) + .5) / 2; D = p.at(u[None], v[:, None], 1.0) - p.CAM; t = ((WC - p.CAM) @ WA) / (D @ WA); return np.linalg.norm(p.CAM + D * t[..., None] - WC, axis=-1) / WR, t
def mouth(h, w, at, a, d):
    """透过弦轮看见的：(盒口那个八角, 抠图说后头是实的那一片)。后一片里不在盒口里的，是卷叶、泪滴底下的暗处，跟着弦轮走。a：抠图的透明；d：和后厅差多少。"""
    q = p.seen(prism()[0][SIDES:2 * SIDES])[:, :2]; end = cv2.fillConvexPoly(np.zeros((h, w), np.uint8), cv2.convexHull(((q - at) * 2).round().astype(np.int32)), 1) > 0; deep = (face(h, w, at)[0] < 1.0) & (a > .97) & (ni.gaussian_filter(d, 1.2) > .05); seven = np.ones((7, 7), np.uint8); return ni.binary_dilation(end, iterations=3), cv2.morphologyEx(cv2.morphologyEx(deep.astype(np.uint8), cv2.MORPH_CLOSE, seven), cv2.MORPH_OPEN, seven) > 0
def art():
    """抠好的那一层里不动的部分：(颜色 线性, 哪儿有东西, 左上角)。"""
    c, a, at = drape.layer('盒'); x0, y0 = (int(round(q * 2)) for q in at); bg = drape.layer('厅'); x, y = (int(round((at[i] - bg[2][i]) * 2)) for i in (0, 1)); h, w = a.shape; m = a > .5; bg = bg[0][max(y, 0):y + h, x:x + w]; m[:h - len(bg)] &= True; d = np.ones((h, w), np.float32); d[:len(bg)] = np.abs(to_srgb(c[:len(bg)]) - to_srgb(bg)).max(2); m &= ni.gaussian_filter(d, .8) > .042          # 和后厅一个颜色的不是它
    rho, _ = face(h, w, at); poly = lambda q: cv2.fillPoly(np.zeros((h, w), np.uint8), [((A(*q) - at) * 2).round().astype(np.int32)], 1) > 0
    for q in OUT: m &= ~poly(q)
    rim = rho < RIM; m &= ~rim | (rho > 1.0) & ni.binary_dilation(m & ~rim, iterations=10)          # 贴着箍的那一圈跟着弦轮走；挂钩、盒角本来就在它后头的，往里续几个像素，颜色从外头来
    im = cv2.imread(f'{p.WORK}/ref2.png')[y0:y0 + h, x0:x0 + w, ::-1] / np.float32(255); more = np.zeros_like(m); [np.logical_or(more, poly(q), more) for q in MORE]; more[len(im):] = False; c = c.copy(); g = more[:len(im)]; c[:len(im)][g] = to_lin(im[g]); m |= more
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))); n, l, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); m = np.isin(l, 1 + np.nonzero(st[1:, 4] > 60)[0]); n, l, st, _ = cv2.connectedComponentsWithStats((~m).astype(np.uint8), connectivity=4); gap = np.isin(l, 1 + np.nonzero(st[1:, 4] < 60)[0]); q = gap[:len(im)]; c[:len(im)][q] = to_lin(im[q]); m |= gap; had = m & ~rim          # 碎点不要；小洞补上，颜色照图（抠图在洞里留的是黑的）
    V, _ = prism(); hull = lambda q: cv2.fillConvexPoly(np.zeros((h, w), np.uint8), cv2.convexHull(((q - at) * 2).round().astype(np.int32)), 1) > 0; body = hull(p.seen(V)[:, :2]); m |= ni.binary_erosion(body, iterations=9)          # 盒身当中暗得和后厅分不开的几块补实
    end, _ = mouth(h, w, at, a, d); m |= end; hole = end & (rho < 1.075); c = c.copy()          # 透过弦轮看见的盒口：圈和辐条抹掉，只剩后头的暗木头
    y = cv2.morphologyEx(np.where(m, c @ LUM, 0).astype(np.float32), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))); y = np.minimum(ni.gaussian_filter(y, 2.0), .02) + .0012; e = np.maximum(ni.gaussian_filter(hole.astype(np.float32), 1.2), hole)[..., None]; c = c * (1 - e) + e * y[..., None] * A(1.0, .97, 1.02); return drape.bleed(c.astype(np.float32), (hole | (had | ni.binary_erosion(body, iterations=9)) & ~rim).astype(np.float32)), m, at, body


def ring():
    """弦轮外头那道箍，往里斜着收：(点 (十二圈, 九十七, 3), 三角)。"""
    a = np.linspace(0, TAU, 97); prof = A((.985, .000), (1.000, .012), (1.030, .016), (1.064, .006), (1.077, -.016), (1.068, -.050), (1.020, -.076), (.930, -.086), (.878, -.078), (.868, -.064), (.915, -.036), (.985, .000)); P = np.stack([on(r, a, z) for r, z in prof]) + WC; return P, k.outward(P.reshape(-1, 3), drape.tris(*P.shape[:2]))
def band(h, w, at):
    """箍在图上占哪几个像素、是什么颜色：(哪儿, 颜色 线性, 往里收一圈)。边上沾着后厅的，拿旁边箍上的补。"""
    from onto import draw
    P, F = ring(); _, d = draw(P.reshape(-1, 3), F, np.zeros((P[..., 0].size, 1), np.float32), (at[0], at[1], at[0] + w / 2, at[1] + h / 2)); m = ni.binary_dilation(d < 60, iterations=2); im = cv2.imread(f'{p.WORK}/ref2.png')[..., ::-1] / np.float32(255); wall = to_srgb(drape.layer('厅')[0]); g = drape.layer('厅')[2]; y, x = np.arange(h) + int(round(at[1] * 2)), np.arange(w) + int(round(at[0] * 2)); C = im[np.ix_(np.clip(y, 0, len(im) - 1), np.clip(x, 0, im.shape[1] - 1))]; b = wall[np.ix_(np.clip(y - int(round(g[1] * 2)), 0, len(wall) - 1), np.clip(x - int(round(g[0] * 2)), 0, wall.shape[1] - 1))]; far = ni.gaussian_filter(np.abs(C - b).max(2), .7); return m, drape.bleed(to_lin(C), None, m & (far > .07)), ni.binary_erosion(d < 60, iterations=2)
def twigs():
    """弦轮上的辐条、轮毂、卷叶：(颜色 线性, 多透, 左上角, 哪儿是箍)。后头是空的地方听抠图的透明；后头是黑盒口的地方，亮的才是。箍是实的，只要颜色。"""
    c, a, at = drape.layer('盒'); h, w = a.shape; rho, _ = face(h, w, at); bg = drape.layer('厅'); x, y = (int(round((at[i] - bg[2][i]) * 2)) for i in (0, 1)); b = to_srgb(bg[0][max(y, 0):y + h, x:x + w]); far = np.ones((h, w), np.float32); far[:len(b)] = ni.gaussian_filter(np.abs(to_srgb(c[:len(b)]) - b).max(2), .8); Y = ni.gaussian_filter(to_srgb(c) @ LUM, .5); key = np.where(a > .97, ss(.13, .30, Y) * ss(.03, .07, far), a); end, deep = mouth(h, w, at, a, far); key = np.where(deep & ~end, 1, key); out = np.zeros((h, w), np.uint8); [cv2.fillPoly(out, [((A(*q) - at) * 2).round().astype(np.int32)], 1) for q in THORN]; g = (c @ LUM)[..., None] * A(1.04, .99, .99); hoop, C, under = band(h, w, at)          # 半透明的像素，抠图倒推出来的颜色花花绿绿，只留它的亮暗
    return np.where(hoop[..., None], C, np.where((a > .97)[..., None], c, g)).astype(np.float32), np.where(under, 0, np.where(rho > RIM, a * out, np.where(rho > .86, np.where(a > .97, ss(.02, .05, far), a), key))).astype(np.float32), at, hoop
def skin():
    """把补过的那一层记进 drape，配颜色的时候和幕布一样取。"""
    if '盒补' not in drape._L: c, m, at, _ = art(); c = drape.bleed(c, m.astype(np.float32)); drape._L['盒补'] = (np.dstack([to_srgb(c), m]) * 255 + .5).clip(0, 255).astype(np.uint8); c, m, at, drape._L['轮补信'] = twigs(); drape._L['轮补'] = (np.dstack([to_srgb(c), m]) * 255 + .5).clip(0, 255).astype(np.uint8); drape._L['盒补_框'] = drape._L['轮补_框'] = drape._L['盒_框']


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
    c, m, at, body = art(); box = (at[0], at[1], at[0] + m.shape[1] / 2, at[1] + m.shape[0] / 2); V, F = prism(); _, d = draw(V, F, np.zeros((len(V), 1), np.float32), box); hit = d < 60; t = puff(m & ~hit) / 2; i = ni.distance_transform_edt(~hit, return_distances=False, return_indices=True); u = at[0] + (np.arange(m.shape[1]) + .5) / 2; base = np.where(hit, d, d[tuple(i)]); base = np.where(hit, base, ni.gaussian_filter(base, 4)); go = ss(698, 722, u)[None] * ~hit; go = ni.gaussian_filter(go.astype(float), 3); base = base + (20.0 - base) * go; rho, plane = face(*m.shape, at); base = np.where(rho < 1.04, np.maximum(base, plane + .34), base)          # 圈里头看得见的盒口，总在弦轮后头
    P, E, X, n = [], [], [], 0
    for q, hole in rings(m):
        P.append(q); a = np.arange(len(q)); E.append(np.c_[a, (a + 1) % len(q)] + n); n += len(q)
        if hole: T = triangle.triangulate(dict(vertices=q, segments=np.c_[a, (a + 1) % len(q)]), 'p'); g = T['vertices'][T['triangles']]; X.append(g.mean(1)[np.argmax(np.abs(np.cross(np.c_[g[:, 1] - g[:, 0], g[:, 0, 0] * 0], np.c_[g[:, 2] - g[:, 0], g[:, 0, 0] * 0])[:, 2]))])
    T = triangle.triangulate(dict(vertices=np.vstack(P), segments=np.vstack(E), **({'holes': np.array(X)} if X else {})), 'pq24a9'); q, G = T['vertices'], T['triangles']; get = lambda B, o=1: ni.map_coordinates(B.astype(np.float32), (q[:, 1] - .5, q[:, 0] - .5), order=o, mode='nearest'); uv = q / 2 + at; D, t_ = get(base), get(t); edge = np.zeros(len(q), bool); edge[T['vertex_markers'][:, 0] > 0] = True; t_ = np.where(edge, 0, np.minimum(t_, 7.0)); f = p.at(uv[:, 0], uv[:, 1], D - t_ * D * PX); b = p.at(uv[:, 0], uv[:, 1], D + t_ * D * PX + .004); back = G[~get(hit, 0)[G].astype(bool).all(1)]; e = np.cross(f[G[:, 1]] - f[G[:, 0]], f[G[:, 2]] - f[G[:, 0]]); G = np.where((e[:, 1] > 0)[:, None], G[:, ::-1], G); e = np.cross(b[back[:, 1]] - b[back[:, 0]], b[back[:, 2]] - b[back[:, 0]]); back = np.where((e[:, 1] < 0)[:, None], back[:, ::-1], back); return np.vstack([f, b]), np.vstack([G, back + len(f)]), np.vstack([uv, uv]), len(G)


# ---------- 弦轮 ----------
def on(r, a, z=0.0): r, a, z = np.broadcast_arrays(*(np.asarray(q, float) for q in (r, a, z))); return (WS * (np.cos(a) * r)[..., None] + A(0, 0, 1) * (np.sin(a) * r)[..., None] + WA * z[..., None]) * WR          # 轮面上的极坐标 → 离轮心多远
NONE = p.seen(on(1.24, math.radians(-150)) + WC)[:2]          # 图上弦轮外头一处什么都没有的地方：颜色改从这儿取，就是让它看不见
def plain(a, t):
    """箍上左边那一段干净的银面在图上的哪儿：转起来以后，箍、辐条都从那儿取颜色。a：顺着走多远（来回折着取），t：0..1，箍的外沿到里沿。"""
    fold = lambda q: np.abs((np.asarray(q, float) + 1) % 2 - 1); return p.seen(on(1.008 + .044 * fold(t), math.radians(146) + math.radians(36) * fold(a), .012) + WC)[..., :2]
def spare():
    """转起来换上的那一副：图上那片辐条只有正着看才像，转开就是一地碎玻璃。九根枯枝一样的辐条，到了边上分叉；叠了几层的轮毂；箍里头三朵泪滴，外沿几根小刺。返回 (点, 面, 图上的位置)。"""
    P, F, U, n, rg = [], [], [], 0, k.rng(5); e = np.linspace(0, 1, 9); a = np.linspace(0, TAU, 25)
    def add(Q, at, once):          # Q：(一圈圈, 一圈几个点, 3)
        nonlocal n
        G = k.outward(Q.reshape(-1, 3), drape.tris(*Q.shape[:2])); i, j = np.mgrid[:Q.shape[0], :Q.shape[1]]; P.append(Q.reshape(-1, 3)); F.append(G + n); U.append(plain(at + i / (Q.shape[0] - 1) * once, 2 * j / (Q.shape[1] - 1)).reshape(-1, 2)); n += Q.shape[0] * Q.shape[1]
    def twig(C, r, m=6):          # 一根枝，两头收住
        C = np.asarray(C, float); T = unit(np.gradient(C, axis=0)); u = unit(np.cross(T, WA)); v = np.cross(T, u); q = np.linspace(0, TAU, m + 1); r = np.broadcast_to(np.asarray(r, float), (len(C),)) * WR; add(np.vstack([C[:1, None] + 0 * u[:1, None] * q[None, :, None], C[:, None] + (u[:, None] * np.cos(q)[None, :, None] + v[:, None] * np.sin(q)[None, :, None]) * r[:, None, None], C[-1:, None] + 0 * u[:1, None] * q[None, :, None]]), rg.uniform(0, 2), .5)
    for i in range(9):
        b = TAU * i / 9 + .15; w = rg.uniform(-.05, .05); s = 1 if i % 2 else -1; f = b + s * .05
        if i % 3 == 1:          # 一对细的，从轮毂一起走，到边上分开
            for t in (-1, 1): r = np.linspace(.12, .95, 12); twig(on(r, f + t * (.02 + .16 * ((r - .12) / .83) ** 2) + w * np.sin(r * 6), .02 * t), np.linspace(.019, .013, 12))
        else:
            r = np.linspace(.12, .62, 9); q = f + s * .10 * np.sin((r - .12) * 5) + w; twig(on(r, q, .03 * np.sin(r * 5)), np.linspace(.031, .020, 9)); [twig(on(.60 + .35 * e, q[-1] + t * (.20 * e ** 1.2), .02 * t * np.sin(np.pi * e)), np.linspace(.019, .015, 9)) for t in (-1, 1)]; twig(on(.62 + .16 * np.sin(e * 2.2), q[-1] - s * .42 * e ** 1.4), np.linspace(.014, .005, 9), 5)          # 末一根是半道伸出来的卷须
    for b, l, w in ((-1.22, .27, .115), (.62, .17, .070), (2.75, .19, .080)):          # 泪滴：尖朝着轮毂，肚子坐在箍上
        t = np.linspace(0, TAU, 21); y = (1 - np.cos(t)) / 2; x = w * np.sin(t) * (1 - y) ** .55; twig(on(np.hypot(.95 - l * y, x), b + np.arctan2(x, .95 - l * y), .01), .013); c = .93 - l * .42; add(np.stack([on(np.hypot(c + l * .30 * q * np.cos(t), w * .40 * q * np.sin(t)), b + np.arctan2(w * .40 * q * np.sin(t), c + l * .30 * q * np.cos(t)), z) for q, z in ((.02, -.035), (.6, -.028), (1.0, -.004), (.6, .020), (.02, .028))]), rg.uniform(0, 2), .4)
    for r0, z0, h in ((.19, -.05, .05), (.145, .03, .07), (.085, .10, .07)): add(np.stack([on(q * (1 + .05 * np.cos(6 * a)), a, z) for q, z in ((.002, z0 - h), (r0 * .85, z0 - h), (r0, z0 - h * .5), (r0, z0 + h * .3), (r0 * .8, z0 + h * .7), (.002, z0 + h * .8))]), rg.uniform(0, 2), .5)
    for b in (.35, .55, .95, 1.25, 2.5, 4.1, 5.6, 5.8): c = np.linspace(0, 1, 7); twig(on(1.04 + rg.uniform(.10, .18) * c, b + .14 * c ** 2 * (1 if b < 2 else -1)), np.linspace(.017, .003, 7), 5)
    return np.vstack(P) + WC, np.vstack(F), np.vstack(U)
def wheel():
    """弦轮：一道往里斜着收的箍，是实的；辐条、轮毂、卷叶停着的时候是箍当中一片，照图上的透明镂空，轮毂那儿鼓起来；转开了换成 spare() 那一副，箍也换成干净的银面。
    返回 [dict(点, 面, 位=图上的位置, 位2=转开了从图上哪儿取颜色, 实, 露=停着看不看得见, 前=头几个面是图上看得见的)…]。"""
    P, F = ring(); V = P.reshape(-1, 3); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); q = (n * (p.CAM - V[F].mean(1))).sum(1) > 0; i, j = np.mgrid[:P.shape[0], :P.shape[1]]; hoop = dict(点=V, 面=np.vstack([F[q], F[~q]]), 位=p.seen(V)[:, :2], 位2=plain(6 * j / (P.shape[1] - 1), 2 * i / (P.shape[0] - 1)).reshape(-1, 2), 实=1.0, 露=1.0, 前=int(q.sum()))          # 图上看不见的那几面，颜色也从箍在图上的那一圈里取
    r = np.r_[0, .04, .08, .13, .18, .24, np.linspace(.32, .99, 9), 1.07, 1.16, 1.25, 1.36]; t = np.linspace(0, TAU, 49); Q = np.stack([on(q, t, -.035 + .11 * np.exp(-(q / .13) ** 2) - .07 * ss(.76, .86, q)) for q in r]) + WC; G = drape.tris(*Q.shape[:2]); W, H, U = spare()
    return [dict(点=Q.reshape(-1, 3), 面=G, 位=p.seen(Q)[..., :2].reshape(-1, 2), 位2=np.broadcast_to(NONE, (Q[..., 0].size, 2)), 实=0.0, 露=1.0, 前=len(G)), hoop, dict(点=W, 面=H, 位=U, 位2=U, 实=1.0, 露=0.0, 前=0)]
def axle():
    """盒口伸出来、一直接到轮毂的那截音筒的头：一圈圈往里收，黑的。"""
    E = C0 + AX * HALF * .92; d = WC - E; L = np.linalg.norm(d); d = d / L; a = unit(np.cross(d, A(0, 0, 1))); b = np.cross(a, d); return M().put(lathe([(.004, -.02), (.014, -.02), (.018, .30), (.11, .42), (.12, .50), (.10, .70), (.08, .96), (.02, .96)], 14), lambda V: E + a * V[..., :1] + b * V[..., 1:2] + d * V[..., 2:] * L)
def ropes():
    """吊着八音盒和弦轮的线，和从蜡尖垂下来的那根蜡丝。[(一串点, 粗米, 多亮)]，粗和亮是一个数，或者每个点一个。"""
    q = lambda u0, v0, d0, u1, v1, d1: np.array([p.at(u0, v0, d0), p.at(u1, v1, d1)]); r = [(q(607.8, 87, 21.1, 672, -60, 21.0), .009), (q(632.3, 70, 20.8, 644.4, -60, 20.8), .010), (q(632.6, 67, 20.8, 638.5, -60, 20.8), .008), (q(691.5, 37, 20.2, 698, -60, 20.0), .010), (q(711.3, 14, 19.9, 710.6, -60, 19.9), .010), (q(715, 14, 19.9, 716, -60, 19.9), .010)]; return [(C, w, .34) for C, w in r] + drip()
def drip():
    """蜡丝：一截粗一截细，当中快断开，快到地的时候散成三股，都照图上的来。"""
    line = lambda K, n: np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(K)), A(*K)[:, i]) for i in (0, 1)], 1); V = line([(701.6, 298), (702.4, 372), (703.2, 446), (703.6, 520), (702.5, 585)], 110); n = fbm(np.stack([V[:, 1] * .11, V[:, 1] * 0, V[:, 1] * 0 + 4.1], -1), 7, 3); V[:, 0] += fbm(np.stack([V[:, 1] * .05, V[:, 1] * 0 + 9.3, V[:, 1] * 0], -1), 3, 2) * .8; v = V[:, 1]; gap = ss(462, 474, v) * ss(548, 530, v); lit = (.80 - .34 * ss(340, 430, v)) * (1 + .9 * np.clip(n, -.7, .7)) * (1 - .80 * gap); wide = (.0105 - .0045 * ss(340, 430, v)) * (1 + 1.1 * np.clip(n, -.5, .6)) * (1 - .5 * gap)
    o = [(p.at(V[:, 0], v, np.full(len(v), 20.2)), wide, np.clip(lit, .08, 1))]
    for E, w, b in (((700.0, 616.0), .0055, .46), ((703.4, 617.0), .0045, .34), ((707.4, 610.5), .0035, .30)): L = line([(702.5, 584), ((702.5 + E[0]) / 2 + .15, (584 + E[1]) / 2), E], 9); o.append((p.at(L[:, 0], L[:, 1], np.full(9, 20.2)), w, b))
    return o


if __name__ == '__main__':
    V, F, uv, front = sheet(); W, G = prism(.80); Q = M().add(W, G); Q.put(axle()); k.save(f'{p.WORK}/stage/盒.npz', {'件_盒芯': Q}); O = wheel(); np.savez(f'{p.WORK}/stage/盒皮.npz', 点=V, 面=F, 位=uv, 前=front, **{f'轮{i}|{n}': np.broadcast_to(v, (len(q['点']),)) if n in '实露' else v for i, q in enumerate(O) for n, v in q.items()}); print('皮', len(F), '轮', sum(len(q['面']) for q in O))
