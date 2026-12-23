"""灰海的贴图：烧结的灰壳裂成一片片，微微反光；白灰落在上头，积在片和片的缝里，一摊一摊。越靠镜头越焦。
两套：近（X ±17、Y −14.5 到 8，一厘米一个点）、远（X −34 到 66、Y 8 到 42，四厘米一个点）。两套用同一套算法，接得上。
用法：ash.py      存 WORK/灰海近_*.png、灰海远_*.png：颜色、粗糙、起伏（16 位，0 到 65535 对应 −.06 到 .06 米）"""
import os, sys, time, numpy as np
import plan as p
from plan import ss
from skin import lin, noise, srgb
BOX = {'近': (-17, 17, -14.5, 8, .0106), '远': (-34, 66, 8, 42, .036)}          # 左右、前后、一个点多大
def h2(i, s): q = np.asarray(i, np.int64); q = (q * 7919 + s * 104729) & 0x7fffffff; q = ((q ^ (q >> 13)) * 1274126177) & 0x7fffffff; q = ((q ^ (q >> 16)) * 668265263) & 0x7fffffff; return ((q ^ (q >> 15)) & 0xffff) / 65535.0
def n2(x, y, f, s, oct=4): return noise(np.stack(np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float), 1.7), -1), f, s, oct)


def plates(x, y, size, seed, warp=1.0):
    """一片片裂开的灰壳：返回 (离边多远, 片号, 片心 x, 片心 y)。片号是稳的，同一个地方问几次都一样。"""
    from scipy.spatial import cKDTree
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); wx = x + warp * size * (.20 * n2(x, y, .55 / size, seed, 2) + .07 * n2(x, y, 2.4 / size, seed + 1, 3)); wy = y + warp * size * (.20 * n2(x, y, .55 / size, seed + 2, 2) + .07 * n2(x, y, 2.4 / size, seed + 3, 3)); i0, i1, j0, j1 = (int(np.floor(q / size)) for q in (wx.min() - 2 * size, wx.max() + 2 * size, wy.min() - 2 * size, wy.max() + 2 * size)); I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1)); I, J = I.ravel(), J.ravel(); key = (I + 40000) * 90001 + J + 40000; C = np.stack([(I + .08 + .84 * h2(key, seed)) * size, (J + .08 + .84 * h2(key, seed + 9)) * size], 1)
    keep = h2(key, seed + 17) > .74 * ss(-.28, .22, n2(C[:, 0], C[:, 1], .16 / size, seed + 5, 3)); C, key = C[keep], key[keep]          # 有的地方抽掉一些，片就大小不一
    q = np.stack([wx, wy], -1).reshape(-1, 2).astype(np.float32); d, k = cKDTree(C).query(q, k=3, workers=-1); a = C[k[:, 0]]; e = np.minimum(*((d[:, m] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(C[k[:, m]] - a, axis=1)) for m in (1, 2))); return e.reshape(x.shape), key[k[:, 0]].reshape(x.shape), a[:, 0].reshape(x.shape), a[:, 1].reshape(x.shape)
def burnt(x, y): return ss(-6.9, -10.4, y + 1.3 * n2(x, y, .45, 61, 3))          # 有多焦：越靠镜头越焦
def slab(x, y):
    """近处那几片灰壳高低不平、各歪一点。模型和贴图都用它。"""
    e, i, cx, cy = plates(x, y, 1.25, 71); b = .34 * ss(-2.6, -5.0, y) + .66 * burnt(x, y); z = b * (.075 * (h2(i, 1) - .4) + .10 * (h2(i, 2) - .5) * (x - cx) + .12 * (h2(i, 3) - .5) * (y - cy)) * ss(0, .05, e)
    e, i, cx, cy = plates(x, y, .36, 74); return z + b * ss(-.10, .25, n2(x, y, .55, 75, 3)) * (.030 * (h2(i, 1) - .3) + .16 * (h2(i, 2) - .5) * (x - cx) + .20 * (h2(i, 3) - .4) * (y - cy)) * ss(0, .03, e)          # 大片里再碎成小片，也各歪各的


def small(f, x, y, *a, step=4):          # 起伏慢的噪声，先算小图再放大
    from scipy.ndimage import zoom
    q = f(x[1::step, 1::step], y[1::step, 1::step], *a); r = zoom(q, step, order=1, grid_mode=True, mode='nearest'); return np.pad(r, ((0, max(0, x.shape[0] - r.shape[0])), (0, max(0, x.shape[1] - r.shape[1]))), mode='edge')[:x.shape[0], :x.shape[1]]
def paint(x0, x1, y0, y1, u):
    x, y = np.meshgrid(np.arange(x0 + u / 2, x1, u), np.arange(y0 + u / 2, y1, u)); near = u < .02; N = lambda f, s, o=4: small(n2, x, y, f, s, o); e, i, cx, cy = plates(x, y, 1.25, 71); b = small(burnt, x, y); grain = n2(x, y, 9 if near else 5, 62, 3) if near else 0 * x
    wide = .015 + .20 * ss(-.05, .42, N(.38, 63, 3)) * ss(-.5, .35, N(1.4, 64, 3)); vein = (1 - ss(.35, 1.0, (e + .035 * grain) / wide)) * ss(-.22, .20, N(.24, 73, 3))                                                                     # 缝里的白灰，有的地方宽有的地方断
    heap = N(.30, 65, 5) * .62 + N((.75, 1.5, 1), 66, 5) * .52 + .10 * grain; calm = N(.10, 67, 2); lane = np.exp(-(y / 2.6) ** 2); patch = ss(.09, .24, heap - .10 * calm - .03 * lane); pw = np.clip(np.maximum(vein * .92, patch), 0, 1) * (1 - .30 * b)
    t = 6.75 + .55 * (h2(i, 4) - .5) * 2 + .30 * N(1.1, 68, 4); t = t * (1 - b) + b * (2.5 + .9 * (h2(i, 5) - .5) + .5 * N(2.2, 69, 4)); W = 8.85 + .35 * N(1.7, 70, 4); W = W * (1 - b) + b * 6.0; h = .010 * (h2(i, 6) - .5) + .014 * np.exp(-e / .06) + .006 * pw; rough = .22 + .12 * h2(i, 7) + .10 * N(2.0, 72, 3) + .30 * b
    if near:
        e2, i2, _, _ = plates(x, y, .30, 81); on = ss(-.02, .30, small(n2, x, y, .5, 82, 3) + .35 * b); crack = (1 - ss(.0035, .011, e2)) * on * (1 - pw); t = t * (1 - .30 * crack) + .16 * (h2(i2, 1) - .5) * on; h += (.004 * (h2(i2, 2) - .5) - .006 * crack) * on * (1 + 2 * b); rough = rough + .10 * (h2(i2, 3) - .5) * on
    edge = (1 - ss(.006, .026, e + .012 * grain)) * (1 - pw) * (1 if near else .6); t = t * (1 - .35 * edge); col = lin(t)[..., None] * np.array([.99, 1, 1.02]) * (1 - pw[..., None]) + lin(W)[..., None] * np.array([1.012, 1, .975]) * pw[..., None]; rough = np.clip(rough * (1 - pw) + .88 * pw, .12, 1)
    if near:                                                                                                                                                                # 焦黑的细屑和一点点碎瓷
        r = p.rng(83); im = np.zeros(x.shape, np.float32); hh, ww = x.shape
        for n, lo, hi, v in ((26000, .5, 1.6, 1.0), (2600, 1.2, 3.2, 1.0), (1500, .7, 2.2, -1.0)):
            X, Y = r.uniform(x0, x1, n), y0 + (y1 - y0) * r.random(n) ** (1.35 if v > 0 else 1.0); keep = r.random(n) < (.25 + .75 * ss(-.1, .4, n2(X, Y, .6, 84, 3))) * (.35 + .65 * ss(1.5, 5, np.abs(Y))); X, Y = X[keep], Y[keep]
            for a, c, q, an in zip(((X - x0) / u).astype(int), ((Y - y0) / u).astype(int), r.uniform(lo, hi, len(X)), r.uniform(0, 3.2, len(X))):
                R = int(np.ceil(q)); s = np.s_[max(0, c - R):min(hh, c + R + 1), max(0, a - R):min(ww, a + R + 1)]; yy, xx = np.mgrid[s]; f = np.hypot((xx - a) * np.cos(an) + (yy - c) * np.sin(an), ((yy - c) * np.cos(an) - (xx - a) * np.sin(an)) * 1.6) < q; im[s] = np.where(f, v, im[s])
        k = np.abs(im)[..., None]; col = col * (1 - .85 * k) + .85 * k * np.where(im[..., None] > 0, lin(2.2), lin(9.0)); rough = np.where(im > 0, .7, np.where(im < 0, .35, rough)); h += .006 * np.abs(im)
    return srgb(col), rough, h


if __name__ == '__main__':
    from PIL import Image
    for n, bx in BOX.items():
        t = time.time(); c, r, h = paint(*bx); Image.fromarray((c[::-1] * 255 + .5).astype(np.uint8)).save(f'{p.WORK}/灰海{n}_颜色.png', compress_level=1); Image.fromarray((r[::-1] * 255 + .5).astype(np.uint8)).save(f'{p.WORK}/灰海{n}_粗糙.png', compress_level=1); Image.fromarray((np.clip((h[::-1] + .06) / .12, 0, 1) * 65535 + .5).astype(np.uint16)).save(f'{p.WORK}/灰海{n}_起伏.png', compress_level=1); print(n, c.shape, round(time.time() - t, 1), 's', flush=True)
