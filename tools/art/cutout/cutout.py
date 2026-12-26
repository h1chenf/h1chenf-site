"""把一张图从近到远拆成一层层、立起来用的几样共用的活：描边收紧、补背后、算透明、裁下来。
坐标都按原图的像素写，SCALE 是干活的图比原图大几倍，MARGIN 是左右各往外接几个原图像素。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'underground'))
import cv2, numpy as np
from scipy import ndimage as ni
from fill import fill
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
K = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
grow = lambda m, r: cv2.dilate(m.astype(np.uint8), K(int(r))) > 0
thin = lambda m, r: cv2.erode(m.astype(np.uint8), K(int(r)), borderValue=1) > 0
g = lambda x: np.sqrt(np.clip(x, 0, 1)).mean(-1)          # 看着多亮


class Sheet:
    def __init__(s, w, h, scale, margin): s.w, s.h, s.k, s.m = w, h, scale, margin; s.H, s.W = h * scale, (w + 2 * margin) * scale
    def spot(s, q): return np.round([((u + s.m) * s.k, v * s.k) for u, v in q]).astype(np.int32)
    def poly(s, *P):
        m = np.zeros((s.H, s.W), np.uint8)
        for q in P: cv2.fillPoly(m, [s.spot(q)], 1)
        return m > 0
    def lines(s, L, wide=6):
        """几根线占的地方：每根是一串点，wide 是原图上多宽。"""
        m = np.zeros((s.H, s.W), np.uint8)
        for q in L: cv2.polylines(m, [s.spot(q)], False, 1, int(wide * s.k))
        return m > 0
    def x(s): return (np.arange(s.W) + .5) / s.k - s.m          # 每一列在原图上是第几列
    def y(s): return (np.arange(s.H) + .5) / s.k


def around(m, pad, shape): y, x = np.nonzero(m); return np.s_[max(y.min() - pad, 0):min(y.max() + pad, shape[0]), max(x.min() - pad, 0):min(x.max() + pad, shape[1])]


def snap(a, m, r0, r1, never=None):
    """手描的轮廓 m 贴着明暗收紧：只有离轮廓往里 r0、往外 r1 个像素的一圈里才猜。never：一定不是它的地方。"""
    near = grow(m, r1); t = np.where(thin(m, r0), 1, np.where(near, np.where(m, 3, 2), 0)).astype(np.uint8)
    if never is not None: t[never] = 0
    s = around(near, 40, m.shape); c = t[s].copy(); q = (255 * np.sqrt(np.clip(a[s], 0, 1))).astype(np.uint8)[..., ::-1].copy(); cv2.setRNGSeed(1); cv2.grabCut(q, c, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK); f = np.zeros(m.shape, np.uint8); f[s] = (c == 1) | (c == 3); n, lab, st, _ = cv2.connectedComponentsWithStats(f, connectivity=4); small = st[:, 4] < 60; small[0] = False; f[small[lab]] = 0; return f > 0


def pull(a, ok):
    """空着的地方从四周平滑地接过来：缩小再放大，一层层补。"""
    if min(ok.shape) < 3 or ok.all(): return np.where(ok[..., None], a, a[ok].mean(0) if ok.any() else 0)
    w = ok.astype(np.float32); h, x = ok.shape; S = lambda q: cv2.resize(q, ((x + 1) // 2, (h + 1) // 2), interpolation=cv2.INTER_AREA); n = S(w); q = S(a * w[..., None]) / np.maximum(n, 1e-6)[..., None]; q = pull(q, n > .2); return np.where(ok[..., None], a, cv2.resize(q, (x, h), interpolation=cv2.INTER_CUBIC))


def patch(a, hole, ok, span, r=3, levels=4, seed=3, weight=.35, reach=200, steps=90):
    """照着四周补：大的明暗顺着四周接过去，细纹从 ok 里找像的搬来。span：上下最多隔几行找。"""
    if not hole.any(): return a.copy()
    y, x = np.nonzero(hole); s = np.s_[max(y.min() - 90, 0):min(y.max() + 90, a.shape[0]), max(x.min() - reach, 0):min(x.max() + reach, a.shape[1])]; A, H, O = a[s], hole[s], ok[s] & ~hole[s]; base = pull(A, O); q = fill(np.where((O | H)[..., None], A, base), H | ~O, O, guide=ni.gaussian_filter(np.sqrt(np.clip(base, 0, 1)).mean(-1), 6), weight=weight, span=span, r=r, levels=levels, seed=seed, first=base.astype(np.float32), steps=steps); b = a.copy(); b[s] = np.where(H[..., None], np.clip(q, 0, 1), A); return b


def smooth(a, hole, ok, blur=8, keep=1.0):
    """雾里、墙上这类没什么东西的地方：明暗从四周顺过来，细纹整块挪过来贴。"""
    s = around(hole, 260, hole.shape); A, H, O = a[s], hole[s], ok[s] & ~hole[s]; base = pull(A, O); low = np.dstack([ni.gaussian_filter(base[..., i], blur) for i in range(3)]); fine = np.where(O[..., None], A - low, 0); i = ni.distance_transform_edt(~O, return_distances=False, return_indices=True); y, x = np.mgrid[:H.shape[0], :H.shape[1]]; far = 2 * i[1] - x; far = np.clip(far, 0, H.shape[1] - 1); b = a.copy(); b[s] = np.where(H[..., None], np.clip(low + keep * fine[y, far], 0, 1), A); return b


def soft(f, r=.9): return ss(.30, .82, ni.gaussian_filter(f.astype(np.float32), r))


def least(a, B):
    """刚好够叠出原图 a 的透明度（底下是 B），和这时候该是什么颜色。"""
    al = np.where(a > B, (a - B) / np.maximum(1 - B, 1e-3), (B - a) / np.maximum(B, 1e-3)).max(-1); return al


def colour(a, B, al, floor=.02): return np.clip((a - (1 - al[..., None]) * B) / np.maximum(al, floor)[..., None], 0, 1)


def over(B, C, al): return B + (C - B) * al[..., None]


def bleed(C, al):
    """透明的地方也填上最近的颜色，缩小的时候边上才不发黑。"""
    i = ni.distance_transform_edt(al < .02, return_distances=False, return_indices=True); return C[tuple(i)]


def crop(S, C, al, pad=6):
    """只留有东西的那一块。返回 (RGBA, 在原图上的左上右下)。"""
    ys, xs = np.nonzero(al > .004); y0, y1, x0, x1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, S.H), max(xs.min() - pad, 0), min(xs.max() + pad + 1, S.W); s = np.s_[y0:y1, x0:x1]; return (np.dstack([bleed(C[s], al[s]), al[s]]) * 255 + .5).clip(0, 255).astype(np.uint8), np.array([x0 / S.k - S.m, y0 / S.k, x1 / S.k - S.m, y1 / S.k])
