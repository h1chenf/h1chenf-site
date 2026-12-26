"""把用户的图从近到远一层层拆开：抠下来一层，它背后被挡住的地方照着四周补上，再抠下一层。停在图上那个镜头，几层叠回去和原图一样；镜头往两边挪，露出来的是补的。
左岸、右岸、白针互不挡着，分开算，四核上一分钟。
用法：cut.py [针]          存 WORK/层.npz（每层：颜色、透明、在图上哪一块）；针：只重做白针和它背后"""
import os, sys, time
if __name__ == '__main__': os.environ.setdefault('OMP_NUM_THREADS', '2')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy import ndimage as ni
import plan as p
from fill import fill
from shapes import SHAPES, GAPS, HANG
M = p.MARGIN; GW, GH = p.W + 2 * M, p.H
SIDES = {'左': (0, 840 + M, ('礁左', '城左近', '城左中', '塔左'), ('乳左',)), '右': (1260 + M, GW, ('礁右', '近塔右', '城右中'), ('乳右',))}          # 一边：图上从哪列到哪列、从近到远有哪几层、最后抠哪丛钟乳石
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
K = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
U = np.arange(GW) - M + .5; FOOT = np.interp(U, p.SHORE[:, 0], p.SHORE[:, 1]); LAND = np.arange(GH)[:, None] + .5 < FOOT[None] + .5


def poly(P):
    m = np.zeros((GH, GW), np.uint8); cv2.fillPoly(m, [np.round([(u + M, v) for u, v in P]).astype(np.int32)], 1); return m


def snap(a, m, r0, r1, gaps=()):
    """手描的轮廓 m 贴着明暗收紧。a：0..1 的图；离轮廓往里 r0、往外 r1 个像素的一圈里才猜。"""
    g = (255 * np.sqrt(np.clip(a, 0, 1))).astype(np.uint8)[..., ::-1].copy(); near = cv2.dilate(m, K(r1)); t = np.where(cv2.erode(m, K(r0), borderValue=1) > 0, 1, np.where(near > 0, np.where(m > 0, 3, 2), 0)).astype(np.uint8)
    for q in gaps: t[q > 0] = 0
    y, x = np.nonzero(near); s = np.s_[max(y.min() - 40, 0):y.max() + 40, max(x.min() - 40, 0):x.max() + 40]; c = t[s].copy(); cv2.setRNGSeed(1); cv2.grabCut(g[s], c, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK); f = np.zeros(m.shape, np.uint8); f[s] = (c == 1) | (c == 3)
    lab, n = ni.label(f); big = np.bincount(lab.ravel()); f[(big[lab] < 60)] = 0; return f > 0


def soft(f): return ss(.30, .82, ni.gaussian_filter(f.astype(np.float32), .9))


def patch(a, hole, ok, span, r=3, levels=4):
    """照着四周补：只在要补的地方附近算，省时间。"""
    if not hole.any(): return a.copy()
    y, x = np.nonzero(hole); s = np.s_[max(y.min() - 150, 0):y.max() + 60, max(x.min() - 260, 0):x.max() + 260]; q = fill(a[s], hole[s], ok[s], span=span, r=r, levels=levels, seed=3); b = a.copy(); b[s] = np.where(hole[s][..., None], np.clip(q, 0, 1), a[s]); return b


def peel(now, b, al): return np.clip((now - (1 - al[..., None]) * b) / np.maximum(al, .25)[..., None], 0, 1)


def side(n):
    """一岸：先把图往外接一条，再从近到远抠。返回 {层: (颜色, 透明)}，最后一个是抠空以后剩下的。"""
    x0, x1, solid, hang = SIDES[n]; c = np.s_[:, x0:x1]; im = cv2.imread(p.REF)[..., ::-1].astype(np.float32) / 255; a = cv2.copyMakeBorder(im, 0, 0, M, M, cv2.BORDER_REPLICATE)[c]; land = LAND[c]; reef = cv2.dilate(poly(SHAPES['礁' + n][0]), K(6))[c] > 0; out = ((U < 0) | (U > p.W))[None, x0:x1] & np.ones_like(land); a = patch(a, out & (land | reef), ~out & (land | reef), 50); L = {}; now = a
    for q in solid:
        P, r0, r1 = SHAPES[q]; f = snap(now, poly(P)[c], r0, r1); front = q.startswith('礁'); f &= land | front; al = soft(f); hole = (cv2.dilate(f.astype(np.uint8), K(5)) > 0) & land; b = patch(now, hole, land & ~hole, 46)
        L[q] = (peel(now, b, al), al)
        if front: b = level(b, land)
        warm = hole & (b[..., 0] > b[..., 2] + .015); b[warm] = b[warm].mean(-1, keepdims=True) * (.97, 1.0, 1.05)          # 从蜡壳上搬过来的赭色，搁在黑城脚下像着了火
        now = b
    for q in hang:          # 钟乳石：比身后亮的才算它的，暗的地方让后头透过来
        P, lo, hi = HANG[q]; g = ni.gaussian_filter(np.sqrt(now.max(-1)), 1.2); al = ss(lo, hi, g) * ss(.35, .75, ni.gaussian_filter(poly(P)[c].astype(np.float32), 5)); hole = (cv2.dilate((al > .08).astype(np.uint8), K(4)) > 0) & land; b = patch(now, hole, land & ~hole, 60); L[q] = (peel(now, b, al), al); now = b
    return n, L, now, a


def level(b, land):
    """水边以下的行：照着最后一行岸往下抹，免得水的颜色混进来。"""
    y = np.where(land, np.arange(GH)[:, None], 0).max(0) - 1; return np.take_along_axis(b, np.repeat(np.minimum(np.arange(GH)[:, None], y[None])[..., None], 3, -1), 0)


def needle(a):
    """白针：边上一圈发亮的晕也归它，跟着它一起挪。背后是一团雾，从两边顺着接过来，细纹借外头的。"""
    P, r0, r1 = SHAPES['针']; m = poly(P); f = snap(a, m, r0, r1, [poly(q) for q in GAPS['针']]); wide = cv2.dilate(f.astype(np.uint8), K(26)) > 0; b = level(a, LAND); hole = wide & LAND
    low = pull(b, ~hole & LAND); base = ni.gaussian_filter(low, (5, 5, 0)); base = np.where(hole[..., None], base, b); near = ni.gaussian_filter(np.where((~hole)[..., None], b, base), (6, 6, 0)); fine = b - near; e = np.arange(GW)
    L = np.where(hole.any(1), hole.argmax(1), GW // 2); R = np.where(hole.any(1), GW - 1 - hole[:, ::-1].argmax(1), GW // 2); L, R = (ni.gaussian_filter1d(q.astype(float), 6) for q in (L, R)); mid = (L + R)[:, None] / 2; u = np.where(e[None] < mid, 2 * L[:, None] - e[None], 2 * R[:, None] - e[None]); u = np.clip(np.round(u), 0, GW - 1).astype(int); far = np.minimum(np.abs(e[None] - L[:, None]), np.abs(e[None] - R[:, None])); far2 = np.clip(e[None] + np.where(e[None] < mid, -1, 1) * int((mid[:, 0] - L).max() + 30), 0, GW - 1); take = lambda q: np.take_along_axis(fine, np.repeat(q[..., None], 3, -1), 1); w = ss(6, 34, far)[..., None]; tex = (take(u) * (1 - w) + take(far2) * w) * np.exp(-far / 90)[..., None]          # 只有贴边一条照镜子，再往里整块挪过来：照宽了左右对称，像一张脸
    B = np.where(hole[..., None], np.clip(base + tex, 0, 1), b); w = ni.gaussian_filter(hole.astype(np.float32), 1.5)[..., None]; B = b + (B - b) * np.clip(w * 1.3, 0, 1)
    g = lambda x: np.sqrt(np.clip(x, 0, 1)).mean(-1); bright = ni.gaussian_filter(ni.grey_dilation(np.where(f, g(a), 0), size=(15, 15)), 6); t = (g(a) - g(B)) / np.maximum(bright - g(B), .08); deep = ni.distance_transform_edt(m > 0); inside = soft(f); al = np.where((deep > 46) | ~LAND, inside, inside * np.maximum(ss(.20, .52, t), ss(30, 46, deep)))
    least = np.where(a > B, (a - B) / np.maximum(1 - B, 1e-3), (B - a) / np.maximum(B, 1e-3)).max(-1); ring = np.clip(least * 1.02, 0, 1) * wide          # 晕：刚好够叠出原图的那么一点
    al = np.where(LAND | (f > 0), np.maximum(al, np.where(LAND, ring, 0)), 0); al = np.where(np.arange(GH)[:, None] < 822, al, 0); C = np.clip((a - (1 - al[..., None]) * B) / np.maximum(al, .02)[..., None], 0, 1)
    v = np.arange(GH)[:, None] + .5; x = U[None] - np.interp(v, [806, 831.5], [1011.2, 1010.2]); w = np.interp(v, [806, 831.5], [2.3, .6]); tail = ss(w + .9, w - .7, np.abs(x)) * ss(804, 812, v) * (v < 831.5); C = np.where((tail > al)[..., None], (1.0, 1.0, 1.0), C); al = np.maximum(al, tail); return (C, al), B          # 图上针尖化在水面那团亮里，照着它的斜度接到离水三厘米


def pull(a, ok):
    """空着的地方从四周平滑地接过来：缩小再放大，一层层补。"""
    if min(ok.shape) < 3 or ok.all(): return np.where(ok[..., None], a, a[ok].mean(0) if ok.any() else 0)
    w = ok.astype(np.float32); h, x = ok.shape; S = lambda q: cv2.resize(q, ((x + 1) // 2, (h + 1) // 2), interpolation=cv2.INTER_AREA); n = S(w); q = S(a * w[..., None]) / np.maximum(n, 1e-6)[..., None]; q = pull(q, n > .2); return np.where(ok[..., None], a, cv2.resize(q, (x, h), interpolation=cv2.INTER_CUBIC))


def bleed(C, al):
    """透明的地方也填上最近的颜色，缩小的时候边上才不发黑。"""
    i = ni.distance_transform_edt(al < .02, return_distances=False, return_indices=True); return C[tuple(i)]


def crop(C, al, x=0):
    """只留有东西的那一块。返回 (RGBA, 在图上的左上右下)。"""
    ys, xs = np.nonzero(al > .004); y0, y1, x0, x1 = max(ys.min() - 6, 0), min(ys.max() + 7, al.shape[0]), max(xs.min() - 6, 0), min(xs.max() + 7, al.shape[1]); s = np.s_[y0:y1, x0:x1]; return (np.dstack([bleed(C[s], al[s]), al[s]]) * 255 + .5).clip(0, 255).astype(np.uint8), np.array([x0 + x - M, y0, x1 + x - M, y1])


def main():
    t = time.time(); im = cv2.imread(p.REF)[..., ::-1].astype(np.float32) / 255; o = {}; far = cv2.copyMakeBorder(im, 0, 0, M, M, cv2.BORDER_REPLICATE); whole = far.copy()
    if '针' in sys.argv: old = np.load(f'{p.WORK}/层.npz'); o = {k: old[k] for k in old.files if not k.startswith(('针', '远'))}; far = np.load(f'{p.WORK}/岸.npy')
    else:
        with ProcessPoolExecutor(2) as ex:
            for n, L, rest, a in ex.map(side, SIDES):
                x0, x1 = SIDES[n][:2]; w = np.clip((x1 - 1 - np.arange(x0, x1)) / 40 if x0 == 0 else (np.arange(x0, x1) - x0) / 40, 0, 1)[None, :, None]; far[:, x0:x1] += (rest - far[:, x0:x1]) * w; whole[:, x0:x1] = a
                for q, (C, al) in L.items(): o[q], o[q + '_框'] = crop(C, al, x0)
                print(n, {q: int((al > .5).sum()) for q, (C, al) in L.items()}, round(time.time() - t, 1), flush=True)
        P, r0, r1 = SHAPES['岛']; f = snap(whole, poly(P), r0, r1); o['岛'], o['岛_框'] = crop(whole, soft(f)); np.save(f'{p.WORK}/岸.npy', far); np.save(f'{p.WORK}/全.npy', whole)
    whole = np.load(f'{p.WORK}/全.npy') if '针' in sys.argv else whole; (C, al), far = needle(np.where(LAND[..., None], far, whole)); o['针'], o['针_框'] = crop(C, al); far = level(far, LAND); o['远'], o['远_框'] = (np.dstack([far, np.ones((GH, GW))]) * 255 + .5).clip(0, 255).astype(np.uint8), np.array([-M, 0, p.W + M, GH]); np.savez(f'{p.WORK}/层.npz', **o); print('针', round(time.time() - t, 1), {n: q.shape[:2] for n, q in o.items() if not n.endswith('_框')})
    b = far.copy()
    for n in ORDER[1:]: q = o[n].astype(np.float32) / 255; x0, y0, x1, y1 = o[n + '_框'] + [M, 0, M, 0]; b[y0:y1, x0:x1] += (q[..., :3] - b[y0:y1, x0:x1]) * q[..., 3:]
    e = np.abs(b - whole)[LAND]; print('叠回去和原图差', round(float(e.mean() * 255), 3), '差过 12 的有', round(float((e.max(-1) * 255 > 12).mean() * 100), 2), '%')


ORDER = ('远', '乳左', '乳右', '塔左', '城右中', '城左中', '城左近', '近塔右', '岛', '针', '礁左', '礁右')          # 从远到近
if __name__ == '__main__': main()
