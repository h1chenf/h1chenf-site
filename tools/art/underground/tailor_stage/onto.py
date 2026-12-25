"""把用户那张图对着他那个镜头投回模型上，后厅一张，两边的黑木塔连台沿一张：停在图上那个镜头和他的图一样；镜头往两边挪，柱子、墙、旧布各在各的远近，真的错开。
图上让裙子、线、音乐盒挡住的地方，先看对面那半边有没有，两边都没有就用模型算出来的光补，明暗跟着四周走。台面上一道道的亮纹、暗纹也从图上取。
用法：onto.py          存 STAGE/图_戏台_{厅,厅深,框,框深,石纹}.png（room.py 配材质的时候会自己跑）"""
import os, pickle, sys, numpy as np, cv2
from scipy import ndimage as ni
import plan as p, drape, wire
import kit as k
from kit import ss
from PIL import Image
A = p.A; K = 2          # 存的图是他那张图的几倍
BOX = (232, 0, 1112, 612)          # 后厅占图上哪一块：左上右下
FLOOR = (-256, 606, 1600, 661)          # 台面占哪一块，两边多留一截
FRAME = (-56, 0, 1400, 768)          # 两边的塔、头上的肋、台沿占哪一块
DEEP = 72.0          # 深浅图最远存到几米
to_lin = lambda x: np.where(x < .04045, x / 12.92, ((np.maximum(x, 0) + .055) / 1.055) ** 2.4); to_srgb = lambda x: np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
is_hall = lambda n: n.startswith(('厅', '旧布', '窗门')) and not n.endswith('外')
is_frame = lambda n: n.startswith(('塔', '肩', '侧幕', '件_台木')) and '过道' not in n          # 铁花门和门后头的过道不算：门会开，图上的门不能留在墙上


def ref(): return np.asarray(Image.open(f'{p.WORK}/ref2.png').convert('RGB'))
def cut(im, box, at=(0, 0)):
    """从一张两倍大的图上取一块；出了边的用边上的。at：这张图的左上角在用户图上哪儿。"""
    x = np.clip(np.arange(round((box[0] - at[0]) * K), round((box[2] - at[0]) * K)), 0, im.shape[1] - 1); y = np.clip(np.arange(round((box[1] - at[1]) * K), round((box[3] - at[1]) * K)), 0, im.shape[0] - 1); return im[np.ix_(y, x)]
def draw(V, F, C, box):
    """点上的数画到图上，近的挡远的。返回 (图, 离镜头几米)。"""
    import sdfkit as sk
    h, w = round((box[3] - box[1]) * K), round((box[2] - box[0]) * K); Z, T, B = np.empty((h, w), np.float32), np.empty((h, w), np.int32), np.empty((h, w, 2), np.float32); S = p.seen(V); q = 1 / S[:, 2]; S = np.c_[(S[:, :2] - box[:2]) * K, -q * 1000]; sk.raster(S, np.c_[F, F[:, 2]].astype(np.int32), Z, T, B); m = T >= 0; f = F[T[m] // 2]; b = np.c_[1 - B[m].sum(1), B[m]] * q[f]; b /= b.sum(1, keepdims=True); o = np.zeros((h, w, C.shape[1]), np.float32); o[m] = sum(C[f[:, i]] * b[:, i:i + 1] for i in range(3)); d = np.full((h, w), DEEP, np.float32); d[m] = -1000 / Z[m]; return o, d
def low(X, w, s=36): w = w.astype(np.float32); f = lambda q: cv2.GaussianBlur(q, (0, 0), s); return f(X * w[..., None]) / np.maximum(f(w), 1e-3)[..., None]


def twin(ok):
    """对面那半边在哪儿：图不是死对称的，中间那扇窗差 4 个像素，两边的长窗往下错 4 个。返回 (取哪一列, 取哪一行)。"""
    h, w = ok.shape; x = np.arange(w) + BOX[0] * K; W = p.W * K; off = np.abs(x - W / 2); dx = np.interp(off, [0, 130, 240, 270], [4, 4, 0, 0]); dy = np.interp(off, [0, 130, 240, 270], [0, 0, 4, 4]); X = np.where(x > W / 2, W - 1 - x + dx, W - 1 - x + dx) - BOX[0] * K; return np.broadcast_to(X, ok.shape).astype(np.float32), (np.arange(h)[:, None] + np.where(x > W / 2, dy, -dy)).astype(np.float32)
STRAND = [(697, 200), (701.5, 200), (701.5, 606), (697, 606)]          # 从音乐盒一直挂到地上的那根蜡丝：抠图的时候没抠干净
def over(L, names, grow):
    """后厅这一块里，哪些地方让 names 这几层挡着；边上多让出 grow 圈。"""
    m = np.zeros(((BOX[3] - BOX[1]) * K, (BOX[2] - BOX[0]) * K), bool)
    for n in names: y, x = np.nonzero(L[n][..., 3] > 40); y, x = y + round((L[n + '_框'][1] - BOX[1]) * K), x + round((L[n + '_框'][0] - BOX[0]) * K); i = (y >= 0) & (y < m.shape[0]) & (x >= 0) & (x < m.shape[1]); m[y[i], x[i]] = True
    return ni.binary_dilation(m, iterations=grow)
def before(L):
    """图上挡在后厅前头的：幕布、裙子、音乐盒，和一根根吊线。音乐盒、幕布的边抠得不全，多让出一圈；裙A 左边那一大片半透明的是后头的旧布，只有黑纱（VEIL）那一片算挡着。"""
    h, w = (BOX[3] - BOX[1]) * K, (BOX[2] - BOX[0]) * K; m = np.zeros((h, w), np.uint8); at = lambda q: ((np.asarray(q, float) - BOX[:2]) * K).round().astype(np.int32)
    for n in L.files:
        if n + '_框' in L.files and n not in ('厅', '地'): b = L[n + '_框']; a = L[n][..., 3]; y, x = np.nonzero(ni.binary_dilation(a > (120 if n == '裙A' else 6), iterations=9 if n == '盒' else 6 if n == '裙A' else 3 if '幕' in n else 1)); y, x = y + round((b[1] - BOX[1]) * K), x + round((b[0] - BOX[0]) * K); i = (y >= 0) & (y < h) & (x >= 0) & (x < w); m[y[i], x[i]] = 1
    Z = np.load(f'{p.WORK}/stage/裙.npz'); [cv2.polylines(m, [at(p.seen(Z[q])[:, :2])], False, 1, 5) for q in Z.files if '|线' in q and not q.endswith('粗')]; cv2.fillPoly(m, [at(STRAND)], 1); import box; few = np.zeros_like(m); [cv2.fillPoly(few, [at(q)], 1) for q in box.MORE + box.CRUMBS + [drape.TRIM]]; m = (m > 0) | ni.binary_dilation(few > 0, iterations=7); few[:] = 0; cv2.fillPoly(few, [at(drape.VEIL)], 1); return m | ni.binary_dilation(few > 0, iterations=3)
PANES = (620, 290, 726, 597)          # 大窗有铅条的那一截
FINE = [(620, 196, 726, 460), (504, 222, 540, 470), (806, 222, 842, 470)]          # 石花、两扇长窗：抠图的时候补得就好，照用
def leads(Q, ok, lum):
    """窗上两边都让裙子挡住的地方：竖着的铅条、石柱每一行都在同一列，横着的每一列都在同一行，拿看得见的凑回来。直接改 Q，返回哪儿补上了。"""
    x0, y0, x1, y1 = ((np.array(PANES) - [BOX[0], BOX[1]] * 2) * K).astype(int); q, m = Q[y0:y1, x0:x1], ok[y0:y1, x0:x1]; L = np.log(lum(q)[..., 0]); b = np.log(lum(low(q, m, 16))[..., 0]); D = np.where(m, L - b, np.nan); top = slice(0, 300); col = np.nan_to_num(np.nanmedian(D[top], 0)); row = np.nan_to_num(np.nanmedian(D - col, 1)); full = low(q, m, 16) * np.exp(col + row[:, None])[..., None]; w = np.clip(ni.distance_transform_edt(m) / 4, 0, 1)[..., None]; Q[y0:y1, x0:x1] = np.where(m[..., None], q * w + full * (1 - w), full); ok[y0:y1, x0:x1] = True
def unstring(Q, ok, lum):
    """两边拱顶上还留着几根竖着的线影子：比左右都亮、上下连成一长条的，抹掉。真的线另外有。"""
    n = 224 * K; i = ni.distance_transform_edt(~ok[:n], return_distances=False, return_indices=True); R, Q = Q, Q[:n][tuple(i)]; L = to_srgb(lum(Q[:n])[..., 0]); d = L - ni.median_filter(L, size=(1, 19)); m = ni.uniform_filter1d(d, 81, axis=0) > .010; x = np.arange(Q.shape[1]) / K + BOX[0]; m &= (x < 556) | (x > 790); m = ni.binary_dilation(m, np.ones((9, 5))); f = np.stack([ni.median_filter(Q[:n, :, i], size=(1, 27)) for i in range(3)], -1); w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)[..., None]; R[:n] = np.where(ok[:n, :, None], Q * (1 - w) + f * w, R[:n])
def seep(D, m):
    """D 只在 m 的地方有数：别处从四边慢慢渗过去，填满，边上接得上。"""
    if min(m.shape) < 6 or m.all(): return np.where(m[..., None], D, (D * m[..., None]).sum((0, 1)) / max(m.sum(), 1))
    h, w = m.shape; w_ = m.astype(np.float32); size = (w // 2, h // 2); a = cv2.resize(w_, size, interpolation=cv2.INTER_AREA); half = cv2.resize(D * w_[..., None], size, interpolation=cv2.INTER_AREA) / np.maximum(a, 1e-4)[..., None]; o = np.where(m[..., None], D, cv2.resize(seep(half.astype(np.float32), a > .01), (w, h), interpolation=cv2.INTER_LINEAR))
    for _ in range(24): o = np.where(m[..., None], D, cv2.blur(o, (3, 3)))
    return o
def mend(P, ok, guess): return np.where(ok[..., None], P, guess + seep(np.where(ok[..., None], P - guess, 0).astype(np.float32), ok))          # 拿 guess 补 P 上看不见的地方：差多少从边上渗进去，接缝看不出来
def streaks(L, ok):
    """墙上、柱子上一道道竖着的细纹：看不见的地方，照同一列上下看得见的续过去。L、返回：对数的亮暗。"""
    w = ok.astype(np.float32); f = lambda q, *s: cv2.GaussianBlur(q, (0, 0), sigmaX=s[0], sigmaY=s[1]); D = np.where(ok, L - f(L * w, 9, .6) / np.maximum(f(w, 9, .6), .02), 0).astype(np.float32); return f(D, .5, 60) / (f(w, .5, 60) + .06)
def hall(V, F, C):
    """V、F：后厅的网格；C：每个点看上去什么颜色（线性，雾已经算进去）。返回 (图 线性, 离镜头几米, 中间的几张)。"""
    L = np.load(f'{p.WORK}/层.npz'); lay = to_lin(cut(L['厅'][..., :3], BOX, L['厅_框'][:2]) / np.float32(255)); P = to_lin(cut(ref(), BOX) / np.float32(255)); ok = ~ni.binary_dilation(before(L), iterations=2); M, d = draw(V, F, C, BOX); lum = lambda q: np.maximum(q @ np.array([.2126, .7152, .0722], np.float32), 1e-5)[..., None]
    B = (to_srgb(P) * 255 + .5).astype(np.uint8); soft = np.dstack([cv2.medianBlur(B[..., i], 17) for i in range(3)]); fine = [np.s_[int((b[1] - BOX[1]) * K):int((b[3] - BOX[1]) * K), int((b[0] - BOX[0]) * K):int((b[2] - BOX[0]) * K)] for b in FINE]
    off = ni.distance_transform_edt(ok); hot = ((B.astype(int) - soft).max(2) > 9) & ok & (off < 26)
    for at in fine: hot[at] = False
    l, n = ni.label(hot, np.ones((3, 3))); hot = (l > 0) & (ni.minimum(off, l, np.arange(n + 1)) <= 2.5)[l]          # 裙子边上漏抠的线头、吊钩的亮点：裙子一转就露在墙上，抹成旁边的颜色。只抹挨着裙子、吊线的，离开一点的亮处是石花、拱边，不能动
    g = np.clip(cv2.GaussianBlur(hot.astype(np.float32), (0, 0), 1.4)[..., None] * 3, 0, 1); P = P * (1 - g) + to_lin(soft / np.float32(255)) * g
    for at in fine: P[at] = np.where(ok[at][..., None], P[at], lay[at]); ok[at] = True
    X, Y = twin(ok); get = lambda q: cv2.remap(q, X, Y, cv2.INTER_LINEAR); good = get(ok.astype(np.float32)) > .99; Pm = get(P); both = ok | good; Q = np.where(ok[..., None], P, Pm * np.clip(lum(low(P, ok)) / lum(low(Pm, good)), .7, 1.4)); Q = to_lin(np.where(both[..., None], mend(to_srgb(P), ok, to_srgb(np.where(good[..., None], Q, low(P, ok, 30)))), 0).astype(np.float32))
    leads(Q, both, lum); unstring(Q, both, lum); base = low(Q, both, 30); far = low(Q, both, 140); e = np.clip(cv2.GaussianBlur(both.astype(np.float32), (0, 0), 30) * 6, 0, 1)[..., None]; base = far + (base - far) * e; hit = d < DEEP; fake = base * np.where(hit[..., None], np.clip(cv2.GaussianBlur(lum(M), (0, 0), 1.6)[..., None] / lum(low(M, hit)), .3, 3) ** .42, 1) * np.exp(np.clip(streaks(np.log(lum(Q)[..., 0]), both), -.5, .5))[..., None]          # 哪儿都没有的：图上四周的明暗，加上模型自己的起伏，再加上下续过来的细纹
    return to_lin(np.clip(mend(to_srgb(Q), both, to_srgb(fake)), 0, 1).astype(np.float32)), d, dict(P=P, M=M, ok=ok, good=good, fake=fake)


def frame(V, F, C):
    """两边的黑木塔、头上的肋和布、台沿：抠好的三层拼在一起；让幕布挡住的地方照四周的明暗补；塔的轮廓外头一圈，图上是暗的布就照图，柱子比图上粗一点也看不出来。返回 (图 线性, 离镜头几米)。"""
    L = np.load(f'{p.WORK}/层.npz'); h, w = (FRAME[3] - FRAME[1]) * K, (FRAME[2] - FRAME[0]) * K; Q, ok = np.zeros((h, w, 3), np.float32), np.zeros((h, w), bool)
    im = cut(ref(), FRAME)
    for n in ('台口左', '台口右', '板'):
        q = L[n]; b = L[n + '_框']; x, y = round((b[0] - FRAME[0]) * K), round((b[1] - FRAME[1]) * K); q = q[:h - y, :w - x]; m = q[..., 3] > 128 if n != '板' else ni.binary_erosion(q[..., 3] > 235, iterations=1, border_value=1); at = np.s_[y:y + q.shape[0], x:x + q.shape[1]]; Q[at] = np.where(m[..., None], to_lin((im[at] if n != '板' else q[..., :3]) / np.float32(255)), Q[at]); ok[at] |= m
    X = np.arange(w) / K + FRAME[0]; out = np.maximum(-X, X - p.W); side = np.round((np.where(X < 0, -X - 1 / K, np.where(X >= p.W, 2 * p.W - 1 / K - X, X)) - FRAME[0]) * K).astype(int); Q, ok, im = Q[:, side] * (1 - .5 * ss(0, 56, out))[:, None], ok[:, side], im[:, side]          # 图外头的（镜头挪到两头才看得见）照镜子接上，越往外越暗
    rim = ni.binary_dilation(ok, iterations=10) & ~ok; m = np.zeros((h, w), np.uint8); [cv2.fillPoly(m, [((np.array(q) - FRAME[:2]) * K).round().astype(np.int32)], 1) for q in drape.SHOULDER.values()]; m = cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0; Q[m] = to_lin(im[m] / np.float32(255)); ok |= m          # 两个上角直接用原图：抠的时候只留了柱子
    M, d = draw(V, F, C, FRAME); lum = lambda q: np.maximum(q @ np.array([.2126, .7152, .0722], np.float32), 1e-5)[..., None]; base, far = low(Q, ok, 24), low(Q, ok, 140); e = np.clip(cv2.GaussianBlur(ok.astype(np.float32), (0, 0), 24) * 6, 0, 1)[..., None]; base = far + (base - far) * e; hit = d < DEEP; fake = base * np.where(hit[..., None], np.clip(cv2.GaussianBlur(lum(M), (0, 0), 1.6)[..., None] / lum(low(M, hit)), .3, 3) ** .5, 1); I = to_lin(im / np.float32(255)); rim &= ~ok & (lum(I) < 1.2 * lum(fake))[..., 0]; Q[rim] = I[rim]; ok |= rim; e = np.clip(ni.distance_transform_edt(ok) / 4, 0, 1).astype(np.float32)[..., None]; return fake * (1 - e) + Q * e, d


ROWS = [613, 617.5, 623, 630, 638.5, 647.5, 654.5]
TONE = [[0.07, -0.25, -1.09, -2.07, -1.27, -0.16, 0.43, 0.6, 0.62, 0.61, 0.67, 0.7, 0.51, 0.19, -0.18, -0.72, -1.46, -1.63, -0.66, 0.04], [-0.01, -0.2, -0.69, -1.14, -0.71, -0.12, 0.24, 0.51, 0.64, 0.68, 0.74, 0.7, 0.54, 0.33, 0.12, -0.21, -0.72, -0.88, -0.35, 0.11], [0.03, 0.07, -0.19, -0.58, -0.22, 0.32, 0.67, 0.83, 0.94, 0.94, 0.95, 0.98, 0.89, 0.68, 0.44, 0.15, -0.08, 0.03, 0.25, 0.37], [-0.01, 0.04, -0.07, -0.2, 0.05, 0.29, 0.35, 0.39, 0.49, 0.55, 0.46, 0.3, 0.15, 0.05, 0.01, -0.02, -0.04, -0.01, 0.17, 0.29], [-0.37, -0.32, -0.36, -0.36, -0.26, -0.29, -0.28, -0.1, 0.07, 0.19, 0.17, 0.02, -0.21, -0.3, -0.4, -0.54, -0.64, -0.63, -0.4, -0.18], [-0.89, -0.81, -0.95, -1.18, -1.27, -1.23, -0.98, -0.59, -0.29, -0.19, -0.22, -0.35, -0.55, -0.59, -0.81, -1.24, -1.35, -1.27, -0.89, -0.53], [-1.44, -1.43, -1.79, -1.99, -1.65, -1.57, -1.56, -1.34, -1.09, -0.79, -0.74, -1.05, -1.48, -1.67, -1.96, -2.05, -1.8, -1.69, -1.31, -1.02]]          # 台面大块的明暗，照图量的：七行（ROWS）、横着二十处，亮几档
HUE = [[[0.0, 0.06, 0.11, 0.06, 0.0], [0.03, 0.09, 0.13, 0.1, 0.05], [0.04, 0.02, 0.05, 0.04, 0.06]], [[0.0, -0.06, -0.14, -0.06, -0.01], [-0.03, -0.08, -0.16, -0.07, -0.04], [0.05, 0.11, 0.01, 0.09, 0.03]]]          # 台面大块的颜色：烘出来的光比图上蓝，红的、蓝的各改几档；近中远三行、横着五处
def stone():
    """台面的花纹：图上那片台面除掉大块的明暗，剩下一道道亮纹、暗纹。返回 (高, 宽, 3) 的倍数，1 是不变。"""
    L = np.load(f'{p.WORK}/层.npz'); g = L['地'][..., :3]; at = L['地_框'][:2]; x = np.arange((FLOOR[2] - FLOOR[0]) * K) + round((FLOOR[0] - at[0]) * K); w = g.shape[1]; x = np.abs(x) % (2 * w - 2); x = np.where(x >= w, 2 * w - 2 - x, x); y = np.arange((FLOOR[3] - FLOOR[1]) * K) + round((FLOOR[1] - at[1]) * K); u = np.arange(len(x)) / K + FLOOR[0]; last = ((659.6 - 1.1 * ss(150, 480, np.abs(u - p.W / 2)) - at[1]) * K).astype(int); C = to_lin(g[np.where(y[:, None] > last, 2 * last - y[:, None], y[:, None]), x[None]] / np.float32(255)); Y = np.log2(np.maximum(C @ np.array([.2126, .7152, .0722], np.float32), 1e-3)); v = y / K + at[1]; ok = (v > 611.0).astype(np.float32)[:, None] * np.ones_like(Y); f = lambda q, sx, sy: cv2.GaussianBlur(q * ok, (0, 0), sx, sigmaY=sy) / np.maximum(cv2.GaussianBlur(ok, (0, 0), sx, sigmaY=sy), 1e-3); D = Y - f(Y, 70, 9)
    thin = D - ni.grey_opening(ni.gaussian_filter1d(D, 5, axis=0), size=(1, 15)); D = D - np.maximum(thin, 0) * ss(.08, .22, ni.uniform_filter1d(thin, 13, axis=0))          # 吊线映下来的那几道竖着的亮线不要
    much = np.clip(.62 / np.sqrt(f(D * D, 90, 16) + 1e-4), 1, 2.0); fade = ss(611.5, 615, v)[:, None]; tint = C / np.maximum(C @ np.array([.2126, .7152, .0722], np.float32), 1e-3)[..., None]; tint = tint / np.maximum(np.stack([f(tint[..., i], 70, 9) for i in range(3)], -1), 1e-3); from scipy.interpolate import RegularGridInterpolator as Grid; T = Grid((ROWS, np.linspace(240, 1095, 20)), ni.zoom(np.array(TONE), 1), bounds_error=False, fill_value=None)(np.stack(np.meshgrid(np.clip(v, ROWS[0], ROWS[-1]), np.clip(u, 240, 1095), indexing='ij'), -1)); T = ni.gaussian_filter(T, (2, 30)); at = np.stack(np.meshgrid(np.clip(v, 615, 651), np.clip(u, 240, 1095), indexing='ij'), -1); hue = np.stack([Grid(((615, 628, 651), np.linspace(240, 1095, 5)), np.array(q))(at) for q in (HUE[0], np.zeros((3, 5)), HUE[1])], -1); return (2 ** (np.clip(D * much, -2.6, 1.6) * fade + T))[..., None] * (1 + (np.clip(tint, .7, 1.4) - 1) * fade[..., None]) * 2 ** hue
GRILLE = [(38.9, 645), (38.9, 495), (41, 478), (44.5, 464), (50, 452), (57, 443.5), (66, 439.5), (71, 439), (77, 441.5), (86.5, 454), (93.5, 467), (98, 481), (100.4, 500), (100.4, 645)]          # 左边那对铁花门在图上的轮廓；右边照镜子
def grille():
    """两对铁花门的镂空：门里头比黑亮的才是铁条。返回 FRAME 那么大的一张，门以外都是 0。"""
    m = cut(ref(), FRAME).max(2).astype(np.float32); a = ss(17, 34, m); n, l, st, _ = cv2.connectedComponentsWithStats((a > .3).astype(np.uint8), connectivity=8); a = np.where(ni.binary_dilation(st[l, 4] * (l > 0) > 10, iterations=2), a, 0); o = np.zeros(m.shape, np.uint8); [cv2.fillPoly(o, [((np.array([(x if t < 0 else p.W - x, y) for x, y in GRILLE]) - FRAME[:2]) * K).round().astype(np.int32)], 1) for t in (-1, 1)]; return a * o
def store(H, d, n, clear=None):
    """一张颜色、一张远近（两个字节）。clear：颜色那张的第四个数，铁花门的镂空用。"""
    g = np.random.default_rng(5); o = (np.clip(to_srgb(H), 0, 1) * 255 + g.random(H.shape)).clip(0, 255).astype(np.uint8); Image.fromarray(o if clear is None else np.dstack([o, (clear * 255 + .5).astype(np.uint8)])).save(f'{p.STAGE}/图_戏台_{n}.png'); q = (np.clip(d / DEEP, 0, 1) * 65535).astype(np.uint16); Image.fromarray(np.dstack([q >> 8, q & 255, q * 0]).astype(np.uint8)).save(f'{p.STAGE}/图_戏台_{n}深.png')
def save(room_, frame_):
    """四张都存好。返回后厅那张（线性）。"""
    H, d, o = hall(*room_); store(H, d, '厅'); Image.fromarray(wire.paint(cut(ref(), BOX), to_srgb(H) * 255, BOX, over(np.load(f'{p.WORK}/层.npz'), ('盒', '白幕左', '白幕右'), 3))).save(f'{p.STAGE}/图_戏台_线.png'); store(*frame(*frame_), '框', grille()); S = stone(); Image.fromarray((np.clip(.5 + np.log2(S) / 6, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{p.STAGE}/图_戏台_石纹.png'); return H
from_ = dict(cam=[float(p.CAM[0]), float(p.CAM[2]), float(-p.CAM[1])], shot=[p.F, p.W / 2, p.HORIZON])          # 那张图的镜头，Godot 的坐标
box = lambda b: [b[0], b[1], b[2] - b[0], b[3] - b[1]]


if __name__ == '__main__': import room; w = pickle.load(open(room.WARMED, 'rb')); save(room.seen(w, is_hall)[:3], room.seen(w, is_frame)[:3])
