"""白幕：左右各一整块布，挂在横杆的滑轮上，半腰一根绑带把它兜到台口外头去。松开绑带，滑轮一个拉着一个往台中央走，褶子自己散开；收回去是倒过来，兜好以后落回图上那个样子。
两边都按右边算（X 从台中央往外），左边最后照镜子；收着的样子各照图上自己那一幅。
用法：curtain.py 右 [几厘米一个点]     存 WORK/cloth/幕右.npz；加“摆”只摆两头的样子，加“放”只放一遍"""
import math, os, pickle, sys, time, numpy as np
from scipy import ndimage as ni
from scipy.interpolate import CubicSpline, PchipInterpolator
import plan as p, cloth
from kit import ss, fbm, unit
A = p.A
WIDE, TALL, RAIL = 15.6, 13.31, 13.35          # 布有多宽多长、横杆多高
TRAIN = .16          # 靠外那头再长出多少，搭在台面上
PLEATS, END = 60, 9.35          # 几个褶；最外头那个滑轮在哪
TWIST = .8          # 收的时候那一把顺手拧过去多少弧度
FPS, EVERY = 60, 6          # 一秒推几格，每几格存一格
# 收着的样子：几根从横杆垂到底的线，照图描（图上第几列、第几行、离镜头几米；写“地”就是贴着台面）。u：布上从里往外第几成。中间的线顺着补，所有的褶都跟着这几根走。
# out：最里头那个滑轮停在哪；tie：绑带停在哪；held：从里往外这么些布兜进绑带，再往外的直直垂着
地 = None
SIDES = {
    '右': dict(out=2.45, tie=A(6.39, 4.45, 6.40), held=.52, line=[
        (0.00, [(850, 0, 19.2), (858, 60, 19.2), (868, 110, 19.2), (882, 150, 19.25), (897, 185, 19.3), (911, 215, 19.3), (926, 242, 19.35), (942, 266, 19.4), (960, 289, 19.45), (980, 309, 19.5), (1002, 320, 19.65), (1020, 309, 19.95), (1030, 280, 20.35), (1032, 300, 20.45), (1031, 340, 20.5), (1032, 380, 20.5), (1043, 420, 20.5), (1058, 470, 20.5)]),
        (0.10, [(866, 0, 19.2), (877, 60, 19.2), (890, 110, 19.2), (907, 155, 19.25), (926, 195, 19.3), (948, 230, 19.35), (972, 257, 19.45), (998, 274, 19.65), (1018, 278, 20.0), (1031, 268, 20.4), (1037, 300, 20.5), (1040, 350, 20.5), (1047, 410, 20.55), (1060, 470, 20.6), (1074, 520, 20.6)]),
        (0.26, [(898, 0, 19.3), (911, 60, 19.3), (926, 115, 19.35), (946, 165, 19.4), (972, 208, 19.55), (1002, 242, 19.8), (1026, 261, 20.2), (1035, 270, 20.5), (1046, 310, 20.55), (1060, 370, 20.6), (1074, 440, 20.65), (1084, 500, 20.65), (1088, 545, 20.7)]),
        (0.44, [(948, 0, 19.7), (960, 60, 19.7), (976, 120, 19.75), (996, 175, 19.9), (1019, 225, 20.2), (1036, 262, 20.5), (1056, 305, 20.6), (1082, 370, 20.7), (1100, 440, 20.75), (1106, 505, 20.8), (1104, 560, 20.85), (1098, 600, 20.9)]),
        (0.58, [(1010, 0, 20.4), (1030, 100, 20.4), (1056, 200, 20.45), (1084, 290, 20.45), (1106, 350, 20.4), (1109, 420, 20.35), (1100, 480, 20.35), (1086, 530, 20.5), (1068, 575, 20.8), (1048, 605, 21.3), (1024, 地, 21.8)]),
        (0.68, [(1062, 0, 20.5), (1080, 150, 20.5), (1104, 290, 20.4), (1118, 360, 20.3), (1121, 430, 20.25), (1114, 495, 20.25), (1101, 550, 20.35), (1084, 596, 20.6), (1064, 地, 20.75)]),
        (0.79, [(1118, 0, 20.5), (1126, 150, 20.5), (1133, 290, 20.35), (1137, 370, 20.25), (1142, 440, 20.2), (1138, 500, 20.2), (1127, 555, 20.2), (1112, 600, 20.25), (1098, 地, 20.3)]),
        (0.88, [(1158, 0, 20.55), (1158, 200, 20.55), (1152, 380, 20.45), (1158, 470, 20.35), (1154, 530, 20.3), (1140, 585, 20.25), (1122, 地, 20.2)]),
        (1.00, [(1192, 0, 20.6), (1192, 300, 20.6), (1186, 480, 20.6), (1176, 580, 20.55), (1166, 地, 20.5)])]),
    '左': dict(out=3.85, tie=A(6.72, 4.45, 4.95), held=.52, line=[
        (0.00, [(938, 0, 19.7), (954, 75, 19.75), (962, 120, 19.8), (978, 180, 19.9), (992, 225, 20.0), (1004, 270, 20.1), (1015, 312, 20.2), (1026, 350, 20.3), (1035, 385, 20.4), (1048, 420, 20.45), (1060, 455, 20.5), (1066, 500, 20.55), (1071, 548, 20.6)]),
        (0.10, [(956, 0, 19.75), (970, 75, 19.8), (980, 130, 19.85), (996, 200, 19.95), (1012, 262, 20.1), (1026, 315, 20.25), (1039, 360, 20.4), (1050, 405, 20.5), (1062, 455, 20.55), (1070, 510, 20.6), (1076, 565, 20.65)]),
        (0.26, [(986, 0, 19.9), (999, 85, 19.95), (1013, 160, 20.05), (1031, 235, 20.2), (1049, 300, 20.35), (1062, 350, 20.5), (1069, 400, 20.6), (1074, 455, 20.65), (1079, 515, 20.7), (1083, 575, 20.75)]),
        (0.44, [(1022, 0, 20.2), (1036, 100, 20.25), (1054, 200, 20.35), (1072, 290, 20.45), (1082, 350, 20.55), (1086, 410, 20.6), (1088, 470, 20.65), (1087, 530, 20.7), (1080, 580, 20.8), (1068, 610, 20.95)]),
        (0.56, [(1048, 0, 20.4), (1062, 120, 20.4), (1078, 240, 20.4), (1093, 340, 20.35), (1097, 400, 20.3), (1093, 460, 20.3), (1083, 515, 20.35), (1066, 560, 20.5), (1044, 598, 20.8), (1014, 地, 21.3)]),
        (0.67, [(1084, 0, 20.5), (1092, 150, 20.5), (1102, 280, 20.35), (1110, 370, 20.25), (1114, 435, 20.2), (1108, 500, 20.2), (1094, 555, 20.3), (1074, 602, 20.5), (1052, 地, 20.65)]),
        (0.78, [(1122, 0, 20.5), (1124, 200, 20.45), (1123, 350, 20.3), (1132, 420, 20.2), (1130, 485, 20.15), (1120, 545, 20.15), (1104, 598, 20.2), (1088, 地, 20.25)]),
        (0.88, [(1158, 0, 20.55), (1156, 200, 20.55), (1148, 380, 20.4), (1149, 450, 20.3), (1145, 520, 20.25), (1134, 580, 20.2), (1118, 地, 20.15)]),
        (1.00, [(1192, 0, 20.6), (1192, 300, 20.6), (1186, 480, 20.6), (1176, 580, 20.55), (1166, 地, 20.5)])])}


def rail(x):
    """横杆在纵深哪儿：当中从弦轮和裙A 的纱之间过去，两头退到黑幕后面。"""
    return 3.15 + 1.35 * ss(4.2, 6.4, x)
def fold(ratio, q=2048):
    """一个褶弯成波浪，布长是占地的 ratio 倍，要弯多深（按占地算）；连同顺着布走几成时横着走了几成、偏了多少。"""
    a, b = 0.0, 5.0; t = np.linspace(0, 1, q)
    for _ in range(40):
        c = (a + b) / 2; l = np.trapezoid(np.sqrt(1 + (c * 2 * np.pi * np.cos(2 * np.pi * t)) ** 2), t); a, b = (c, b) if l < ratio else (a, c)
    s = np.r_[0, np.cumsum(np.hypot(np.diff(t), np.diff(c * np.sin(2 * np.pi * t))))]; return s / s[-1], t, c * np.sin(2 * np.pi * t)
_tab = [(r, *fold(r)) for r in np.r_[np.linspace(1.02, 4.2, 60), np.linspace(4.4, 16, 30)]]
class Rail:
    """顶上一行：每个点在第几个褶、褶里几成。滑轮在每个褶的开头，沿着横杆走。"""
    def __init__(s, m, out, seed=4):
        g = np.random.default_rng(seed); w = 1 + .16 * (g.random(PLEATS) * 2 - 1); s.w = w / w.sum(); s.edge = np.r_[0, np.cumsum(s.w)]; u = np.linspace(0, 1, m); s.k = np.clip(np.searchsorted(s.edge, u, 'right') - 1, 0, PLEATS - 1); s.f = (u - s.edge[s.k]) / s.w[s.k]; s.long = s.w * WIDE
        x = np.linspace(-.5, END + .5, 2000); y = rail(x); s.C = np.stack([x, y], 1); s.S = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]; T = np.gradient(s.C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; s.N = np.stack([-T[:, 1], T[:, 0]], 1); s.a, s.b = np.interp([0, END], x, s.S); s.o = np.interp(out, x, s.S); s.out = out
    def at(s, lead):
        """lead：最里头的滑轮，0 收着、1 到台中央。后头的一个个让它拽着走。"""
        lead = s.o + (s.a - s.o) * lead; op, cl = s.o + (s.b - s.o) * s.edge, lead + (s.b - s.a) * s.edge; K_ = np.minimum(op, cl); o = np.empty((len(s.k), 3)); R = np.array([q[0] for q in _tab]); S = np.empty(len(s.k)); Y = np.empty(len(s.k))
        for j in range(PLEATS): m = s.k == j; w = K_[j + 1] - K_[j]; _, a, t, y = _tab[int(np.argmin(np.abs(R - s.long[j] / w)))]; S[m] = K_[j] + np.interp(s.f[m], a, t) * w; Y[m] = np.interp(s.f[m], a, y) * w
        for i in (0, 1): o[:, i] = np.interp(S, s.S, s.C[:, i]) + Y * np.interp(S, s.S, s.N[:, i])
        o[:, 2] = RAIL; return o
def fields(side, cell=.15):
    """这一边前后不许过的两张高度图：前头是黑幕、几兜、裙A 的纱，后头是吊着的裙子、弦轮。"""
    flip = -1 if side == '左' else 1
    P = {q['名']: q for q in pickle.load(open(f'{p.WORK}/光.pkl', 'rb'))['P']}; nx, nz = int(11 / cell) + 1, int(15 / cell) + 1; lo, hi = np.full((nz, nx), 2.75), np.full((nz, nx), 6.1)
    for n, q in P.items():
        front = n.startswith(('黑幕', '兜_', '肩_', '裙A')) and n != '兜_右后'; back = n.startswith(('裙', '轮', '件_盒皮', '件_盒芯', '后幕', '侧幕', '兜_右后')) and not n.startswith('裙A')
        if not (front or back): continue
        V = q['V'] * [flip, 1, 1]; T = V[q['F']]; T = T[T[..., 0].max(1) > -.5]; V = V[V[:, 0] > -.5]; V = np.vstack([V, T.mean(1), (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 0] + T[:, 2]) / 2]); i, j = np.clip((np.maximum(V[:, 0], 0) / cell).round().astype(int), 0, nx - 1), np.clip((V[:, 2] / cell).round().astype(int), 0, nz - 1); np.maximum.at(lo, (j, i), V[:, 1] + .08) if front else np.minimum.at(hi, (j, i), V[:, 1] - .08)
    lo = ni.gaussian_filter(ni.grey_dilation(lo, (3, 3)), .8); hi = ni.gaussian_filter(ni.grey_erosion(hi, (3, 3)), .8); mid = (lo + hi) / 2; bad = hi - lo < .12; return np.where(bad, mid - .06, lo), np.where(bad, mid + .06, hi), cell


def cord(u, q):
    """绑带是一根穿在布上的绳子，斜着从里边低处穿到外边高处。第 u 成那一列，绳子在横杆往下多长的地方：收好了正好够得着绑带，越靠里越松，坠出一兜。"""
    T = q['tie']; x = q['out'] + (END - q['out']) * u; d = np.sqrt((x - T[0]) ** 2 + (rail(x) - T[1]) ** 2 + (RAIL - T[2]) ** 2); return d * (1.015 + .20 * np.clip(1 - u / q['held'], 0, 1) ** 1.3)
def ring(k, thick, q):
    """绳子收到几成 k（0 到 1）：勒住的那一把布在哪、多粗。顺着绳子那条线从台中央往外走，一路把布捎上，最后停在绑带那儿。"""
    u = q['held'] * k; e = ss(.55, 1, k); at = A(END * u + .15, rail(END * u) + .1, RAIL - cord(u, q)) * (1 - e) + q['tie'] * e; b = math.sqrt(1.5 * max(u, .03) * WIDE * thick * .45 / math.pi / .85); return A(*at, .85 * b, b)


# ---------- 收着的样子 ----------
def lines(side):
    """图上描的那几根线：每根从横杆走到头，返回 [(第几成, 线, 每个点走了多远)…]。"""
    q = SIDES[side]; o = []
    for a, L in q['line']:
        x = q['out'] + (END - q['out']) * a; C = np.array([(x, rail(x), RAIL)] + [p.at(c, r if r is not None else p.HORIZON + p.F * (p.TALL - .02) / d, d) for c, r, d in L]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; C = PchipInterpolator(d, C)(np.linspace(0, d[-1], 600)); C = ni.gaussian_filter1d(C, 9, axis=0, mode='nearest'); o.append((a, C, np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]))
    return o
def plumb():
    """拉严了：一根根从横杆直直垂下来。写法同上。"""
    t = np.linspace(0, 1, 600)[:, None]; return [(a, A(x, rail(x), RAIL) * (1 - t) + A(x, rail(x), .02) * t, t[:, 0] * (RAIL - .02)) for a in np.linspace(0, 1, 9) for x in [END * a]]
def laid(L, R, n, long, vary, clump, much, wave):
    """照这几根线 L 把布摆好：每个点顺着自己那根线走多远就在哪儿，褶子一道道从横杆一直通到底。返回 (n, m, 3)。long：每一列布有多长；vary：褶子宽窄差多少；clump：扎堆扎得多厉害；much：大褶多深；wave：一路上宽窄变几回，自己垂着的只渐渐变一回，不然弯弯曲曲像木纹。"""
    m = len(long); u = np.linspace(0, 1, m); S = np.linspace(0, long.max() + .3, 260); G = []
    for _, C, l in L: w = unit((C[-1] - C[-25]) * [1, 1, float(C[-1][2] > .3)] - [0, 1e-3, 0]); G.append(np.stack([np.interp(S, l, C[:, i]) for i in range(3)], 1) + np.maximum(S - l[-1], 0)[:, None] * w)          # 线比布短：贴着地的接着往外拖，悬着的顺着往下垂
    fine = np.linspace(0, 1, 1601); C = PchipInterpolator([a for a, _, _ in L], np.array(G), axis=0)(fine)          # (列, 段, 3)
    some = lambda f, h, z, o, u=u: fbm(np.stack(np.broadcast_arrays(u[:, None] * f, S[None] * h, 0 * S[None] + z), -1), 31, o); mix = ss(.4, 2.5, S)[None]
    mid = (R.edge[1:] + R.edge[:-1]) / 2; each = CubicSpline(np.linspace(0, S[-1], wave + 1), np.random.default_rng(12).normal(0, 1, (wave + 1, PLEATS)))(S).T; share = np.exp(mix * np.clip(vary * each + clump * 2 * some(PLEATS / 6, .01 * wave, 8, 1, mid), -1.8, 1.5)); share *= R.w[:, None]; share /= share.sum(0); edge = np.vstack([0 * S[None], np.cumsum(share, 0)])          # 每个褶占多宽：有的摊开成一片，有的挤成一道缝，一路还会变
    k = R.k; on = lambda G: np.stack([ni.map_coordinates(G[..., i], [edge[k] * 1600 + share[k] * R.f[:, None] * 1600, np.broadcast_to(np.arange(len(S)), (m, len(S)))], order=1, mode='nearest') for i in range(G.shape[2])], -1)
    D = np.gradient(C, fine, axis=0); T = np.gradient(C, S, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True); D -= (D * T).sum(2, keepdims=True) * T; E = D + T[..., [2, 1, 0]] * [-1, 0, 1] * .6; E = ni.gaussian_filter1d(ni.gaussian_filter1d(E, 5, axis=1), 25, axis=0); C, E, T, w = on(C), on(E), on(T), on(np.linalg.norm(D, axis=2)[..., None])[..., 0]
    E -= (E * T).sum(2, keepdims=True) * T; E /= np.linalg.norm(E, axis=2, keepdims=True); N = np.cross(T, E); N *= np.sign(-N[..., 1].mean())          # E 顺着布横着走，N 朝着看戏的
    step = w * share[k]; ratio = np.clip(R.long[k][:, None] / np.maximum(step, 1e-3), 1.02, 14); r_ = np.array([b[0] for b in _tab]); j = np.abs(r_[None, None] - ratio[..., None]).argmin(2); X, Y = np.empty(j.shape), np.empty(j.shape)
    for c in range(m):
        for g in np.unique(j[c]): _, f, x, y = _tab[g]; i = j[c] == g; X[c, i], Y[c, i] = np.interp(R.f[c], f, x) - R.f[c], np.interp(R.f[c], f, y)
    big = mix * (.075 * some(15, .10, 5, 2) + .05 * np.sin(2 * np.pi * (u[:, None] * PLEATS / 3.1 + .5 * some(4, .07, 9, 2)))) * ss(.05, .4, w / 7.0) * much          # 几道小褶并成一道大的
    P = C + E * (X * step)[..., None] + N * (np.clip(Y * step, -.17, .17) + big)[..., None]; z = P[..., 2]; P[..., 2] = np.where(z < 1, .01 + (z + np.sqrt(z * z + .006)) / 2, z); v = np.linspace(0, 1, n)[:, None] * long; o = np.empty((n, m, 3))          # 贴着台面的褶子不压扁，拱着
    for c in range(m):
        for i in range(3): o[:, c, i] = np.interp(v[:, c], S, P[c, :, i])
    return o


BEND, PACK, EASE, KEEP = 1.5e-6, .3, 4e-4, 1e-3          # 布多硬；收成一把的时候布和布之间让到几成厚；散开、收拢的时候横着斜着松多少；收着的时候往图上那个样子收得多紧
def grid(side, step):
    m = int(WIDE / step) + 1; step = WIDE / (m - 1); n = int(TALL / step / 1.3) + 1; u = np.linspace(0, 1, m); L = lines(side); on = PchipInterpolator([a for a, _, _ in L], [l[-1] + TRAIN if C[-1][2] < .3 else TALL for a, C, l in L])(u); return m, n, step, u, np.maximum(ni.gaussian_filter1d(on, 9), TALL)          # 靠里的下摆离台面一指，拖着地就荡不到台中央；靠外的刚好搭到台面上
def run(side, step=.042, every=EVERY, only=None):
    """返回 (布, {段: [(第几秒, 网)…]})。收着的照图摆、拉严的直直挂着，各坠一坠，就是两头的样子；放一遍，再收回来，中间让布自己走，快停的时候往那头的样子收。"""
    t0 = time.time(); q = SIDES[side]; m, n, step, u, long = grid(side, step); R = Rail(m, q['out']); r = np.arange(n)[:, None]; down = r * long / (n - 1); thick = step * .82; pins = np.arange(m)
    home = np.stack([np.broadcast_to(u * WIDE, (n, m)), 0 * down, down], -1); c = cloth.Cloth([cloth.Panel(home, home=home, bend=BEND, shear=2e-7)], thick=thick, reach=thick * 1.6, wall=.0, band=.5, bite=.3, grip=.2, subs=round(14 * (.12 / step) ** .7)); lo, hi, cell = fields(side); c.walls(lo, hi, 0, 0, cell); c.cord = cloth.f32((down - cord(u, q)).ravel()); c.when = cloth.f32(np.broadcast_to(np.where(u < q['held'], u / q['held'] * .97, 1e9), (n, m)).ravel()); clip = {}; say = lambda k: print(side, k, round(time.time() - t0, 1), 's', flush=True); hug = lambda a: c.hug.__setitem__(slice(None), a)
    firm = c.soft.copy(); weft, bias = slice(c.col[0], c.col[2]), slice(c.col[4], c.col[8])
    def yield_(k):          # 布揉成一团以后横着、斜着都绷得死死的，折痕展不开；散开的那几秒、收成一把的时候，让它像针织的一样松一点。竖着不松，不然自己会坠长
        c.soft[weft] = firm[weft] + EASE * float(k); c.soft[bias] = firm[bias] + EASE * float(k)
    def settle(X, lead, keep, pack, loose, name):          # 摆好的网横竖长短只是大概，让布自己把长短找准
        X[0] = R.at(lead); X[..., 2] = np.maximum(X[..., 2], .02); c.x[:] = X.reshape(-1, 3); c.v[:] = 0; c.shape[:] = c.x; c.hold(pins, X[0]); c.set.slip = 3.0; yield_(loose)
        for i in range(130): hug(4e-3 * (1 - ss(10, 90, i)) + keep); c.set.thick = pack * thick * ss(0, 70, i); c.go()
        say(name); return c.grid()
    hung = settle(laid(plumb(), R, n, long, .5, .15, .8, 1), 1.0, 0, 1, 0, '挂直'); X = laid(lines(side), R, n, long, 1.5, .5, 2.2, 5); rest = settle(X, 0.0, KEEP, PACK, 1, '摆好'); low = ss(.3, 1.2, hung[..., 2]).ravel()
    if only == '摆': return c, {'摆': [(0.0, rest), (1.0, hung)]}
    def release(name, T=2.8, rest_=3.9):
        o = [(0.0, c.grid())]; c.shape[:] = rest.reshape(-1, 3)
        for i in range(int((T + rest_) * FPS)):            # 松开以后让布能穿过自己，不然兜成一团的地方打了结解不开；快停下来的时候往垂好了的样子收，再慢慢管起来
            t = (i + 1) / FPS
            if i == 60: c.shape[:] = hung.reshape(-1, 3)
            yield_(1 - ss(4.2, 5.4, t)); hug(KEEP * (1 - ss(0, .5, t)) ** 2 if i < 60 else cloth.f32(3e-4 * ss(1.2, 4.4, t) ** 2 * low)); c.set.slip = .3 + 1.9 * ss(4.6, 6.2, t); c.set.rub = .15 + .35 * ss(5, 6, t); c.set.thick = thick * (PACK * (1 - ss(.1, .5, t)) + ss(4.4, 5.8, t)); c.go(R.at(ss(.15, .15 + T, t)))
            if (i + 1) % every == 0: o.append((t, c.grid()))
        hug(0); c.shape[:] = rest.reshape(-1, 3); clip[name] = o; say(name)
    def gather(name, T=3.2, rest_=3.0):
        o = [(0.0, c.grid())]
        for i in range(int((T + rest_) * FPS)):
            t = (i + 1) / FPS; k = float(ss(0, 1, min(t / T, 1))); c.set.now = k; c.set.twist = TWIST * (.4 * T < t < T) / (.6 * T); e = ss(.62 * T, T + 1.5, t); c.set.slip = 1.0 + 1.6 * ss(T - .3, T + 1, t); c.set.thick = thick * (1 - ss(.62 * T, .75 * T, t) + PACK * ss(T + 1.2, T + 2.0, t)); yield_(ss(.5 * T, .8 * T, t)); hug(max(1.2e-3, KEEP) * e ** 2); c.go(R.at(1 - ss(.12, 1.06, t / T)), ring(k, thick, q) if t < T * .95 else None)
            if (i + 1) % every == 0: o.append((t, c.grid()))
        c.set.twist = 0; hug(0); yield_(0); clip[name] = o; say(name)
    release('放')
    if only != '放': gather('收')
    return c, clip


if __name__ == '__main__':
    side = next(q for q in sys.argv[1:] if q in SIDES); step = next((float(q) / 100 for q in sys.argv[1:] if q[0].isdigit()), .042); c, clip = run(side, step, only=next((q for q in ('摆', '放') if q in sys.argv), None)); names = [f'{k}{t:.2f}' for k, o in clip.items() for t, _ in o]; np.savez(f'{cloth.HOME}/幕{side}.npz', 名=np.array(names), P=np.array([g for o in clip.values() for _, g in o], np.float32), 面=c.P[0].tris(), 步=step, 长=c.P[0].home[..., 2])
