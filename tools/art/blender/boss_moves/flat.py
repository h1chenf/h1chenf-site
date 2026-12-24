"""快速看姿势：几块网格按颜色画成灰模侧视图（正交），不进 Cycles。"""
import numpy as np, numba as nb
from PIL import Image, ImageDraw, ImageFont
FT = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 15)

@nb.njit(cache=True)
def raster(X, Y, D, C, img, zb):
    H, W = zb.shape
    for f in range(X.shape[0]):
        x0, x1, x2 = X[f, 0], X[f, 1], X[f, 2]; y0, y1, y2 = Y[f, 0], Y[f, 1], Y[f, 2]
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9: continue
        for j in range(max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1) + 1):
            for i in range(max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1) + 1):
                px, py = i + .5, j + .5
                w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / a
                w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / a
                w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6: continue
                d = w0 * D[f, 0] + w1 * D[f, 1] + w2 * D[f, 2]
                if d < zb[j, i]:
                    zb[j, i] = d
                    for k in range(3): img[j, i, k] = C[f, k]

def view(parts, w=640, h=360, ppm=80, x0=-4., z0=-.35, bg=112, note='', dist=None):
    """parts = [(V, F, 颜色)]；画面左边是 x0，底下是 z0。"""
    img = np.full((h, w, 3), bg, np.uint8); zb = np.full((h, w), 1e9)
    gy = h + z0 * ppm
    img[int(gy):] = (96, 92, 88)
    L = np.array([-.35, -.75, .55]); L /= np.linalg.norm(L)
    for V, F, c in parts:
        P = np.asarray(V, float)[F]
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        n *= np.where(n[:, 1:2] > 0, -1, 1)
        s = .42 + .58 * np.clip(n @ L, 0, 1)
        C = np.clip(np.asarray(c, float).reshape(-1, 3) * s[:, None] * 255, 0, 255).astype(np.uint8)
        raster((P[..., 0] - x0) * ppm, h - (P[..., 2] - z0) * ppm, P[..., 1], C, img, zb)
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    for m in range(int(np.ceil(x0)), int(x0 + w / ppm) + 1): d.line([((m - x0) * ppm, gy), ((m - x0) * ppm, gy + 6)], fill=(200, 200, 200))
    d.text((6, 4), note, font=FT, fill=(255, 235, 170)); return im

def sheet(ims, cols, path, q=88):
    w, h = ims[0].size; r = -(-len(ims) // cols); S = Image.new('RGB', (w * cols, h * r))
    for k, i in enumerate(ims): S.paste(i, (k % cols * w, k // cols * h))
    S.save(path, quality=q); return S.size
