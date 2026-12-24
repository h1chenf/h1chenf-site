"""云上风廊用的几张图：白石板的纹、银面上的细丝、最里头那片细花格、天、反光用的四周一圈。
用法：paint.py [哪几张，用逗号隔开]      存到 STAGE（默认 tools/art/godot/underground/stage）"""
import math, os, sys, time, numpy as np
import plan as p, kit as k, lace, tex
from kit import ss, unit
from PIL import Image
STAGE = os.environ.get('STAGE', os.path.join(p.HERE, '..', '..', 'godot', 'underground', 'stage')); OLD_SKY = os.environ.get('WIND_SKY', f'{p.WORK}/天.png')
lin = lambda c: np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92); srgb = lambda x: np.where(x > .0031308, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055, 12.92 * x)


def slab():
    """白石板，一铺 5.2 米。R 粗纹、G 细纹、B 深浅、A 磨得多亮。纹是断断续续的灰脉，顺着一个方向走，旁边带一层云一样的灰。"""
    w = tex.wave; y, x = np.mgrid[0:tex.N, 0:tex.N] / tex.N; near = lambda q, t: np.clip(1 - np.abs(q) / t, 0, 1); line = lambda m, n, much, seed, lo=2, hi=60: np.sin(np.pi * 2 * (m * x + n * y) / 2 + much * w(seed, 2.9, lo, hi) + seed)          # 一道道顺着 (m, n) 走的脉，被揉弯了
    a, b, c = line(2, 4, 1.5, 401), line(4, 6, 2.0, 402), line(6, 10, 2.6, 403, 3, 120); some = ss(-.7, 1.0, w(404, 2.6, 1, 9)); wide = .030 + .05 * ss(.0, 1.8, w(412, 2.2, 2, 30)); coarse = near(a, wide) ** 1.3 * (.15 + .85 * some) + .36 * near(a, .42) ** 2 * some; small = near(b, .050) ** 1.5 * ss(-.4, 1.0, w(405, 2.4, 1, 14)) + .55 * near(c, .07) ** 1.5 * ss(.2, 1.3, w(406, 2.2, 2, 20)); tone = .56 + .075 * w(407, 2.8, 1, 10) + .045 * w(408, 2.0, 3, 60) + .014 * w(409, 1.0, 60, 500); return np.dstack([np.clip(coarse, 0, 1), np.clip(small, 0, 1), np.clip(tone, 0, 1), np.clip(.62 + .20 * w(410, 2.4, 1, 24) + .05 * w(411, 1.4, 20, 300), 0, 1)])
def silver():
    """银白的石头，一铺 1.6 米：顺着竖向的细丝和浅浅的锤痕，像化过又凝住的银。"""
    w = tex.wave; a, b, c = w(421, 2.3, 2, 40, (1, 5)), w(422, 1.8, 8, 160, (1, 7)), w(423, 1.4, 30, 400, (1, 5)); d = w(424, 2.8, 2, 16, (1, 1.6)); h = .0040 * a + .0016 * b + .0004 * c + .0040 * d; return tex.pack(h, 1.6, .56 + .07 * a + .05 * b + .03 * c + .05 * d, .4 * np.clip(tex.bulge(h, 9) - .8, 0, 2) * .5, 1.5)
def marble():
    """台阶、栏杆的灰白石头，一铺 2.4 米：断断续续的灰脉，磨过的面。"""
    w = tex.wave; y, x = np.mgrid[0:tex.N, 0:tex.N] / tex.N; near = lambda q, t: np.clip(1 - np.abs(q) / t, 0, 1); q = np.sin(np.pi * (2 * x + 3 * y) * 2 / 2 * 2 + 1.8 * w(431, 2.9, 2, 60)); r = np.sin(np.pi * (3 * x - 4 * y) * 2 + 2.2 * w(432, 2.8, 3, 90)); v = near(q, .07) ** 1.4 * ss(-.5, 1.0, w(433, 2.5, 1, 10)) + .5 * near(r, .06) ** 1.4 * ss(-.2, 1.2, w(434, 2.3, 2, 16)); h = .0012 * w(435, 1.8, 4, 200) + .0035 * w(436, 2.6, 2, 20) - .0006 * v; return tex.pack(h, 2.4, .58 + .07 * w(437, 2.6, 1, 12) + .035 * w(438, 1.6, 6, 200) - .26 * np.clip(v, 0, 1), np.clip(.1 * v, 0, 1), 1.5)
def fine(w=1024):
    """最里头那片细花格，一铺 7×14 米。RG 凹凸，B 深浅，A 有没有石条。"""
    from scipy.ndimage import gaussian_filter
    W, T = 7.0, 14.0; h = W / w; s = lace.Sheet(W, 0, T, h, 0); [s.bar(P, r, .05) for P, r in lace.fine(W, T)]; D = s.D[:w, :2 * w]; a = np.clip(.5 - D / h, 0, 1); q = gaussian_filter(np.sqrt(np.clip(-D, 0, .04)) * .22, 1.2, mode='wrap'); gx, gz = np.gradient(q, h); r = lambda x: np.clip(x * .5 + .5, 0, 1); im = np.dstack([r(-gx * 1.4), r(-gz * 1.4), np.clip(.55 + q * 14, 0, 1), a]); return im.transpose(1, 0, 2)[::-1]


def sky():
    """天。底子是旧的那张算出来的云海（天.png，正前方在最左边一列）：地平线上加一层白雾，往塔墙那边（人的左手）淡下去。返回 (高, 宽, 3) 线性，只留往下 60 度以上。"""
    S = lin(np.asarray(Image.open(OLD_SKY).convert('RGB')).astype(np.float32) / 255).astype(np.float32); H, W = S.shape[:2]; el = (.5 - (np.arange(H) + .5) / H) * 180; az = (np.arange(W) + .5) / W * 2 * np.pi; pale = lin(np.array([224, 230, 240]) / 255.); f = .62 * np.exp(-(np.maximum(el, 0) / 9) ** 1.2) * (el > 0) + .55 * np.exp(-(np.maximum(-el, 0) / 7) ** 1.1) * (el <= 0); left = ss(.1, .8, -np.sin(az)); m = np.clip(f[:, None] + .34 * left[None] * np.exp(-np.maximum(el, 0) / 60)[:, None], 0, .9)[..., None]; S = S * (1 - m) + pale * m; return S[:int(H * (.5 + 60 / 180))]
def around(S, w=512, inner=False):
    """反光用的四周一圈：天糊小，左手边换成塔墙的灰（不然背着天的面也映出一片亮云）；inner：左手边是塔里头那团蓝灰的雾，打光用。存的是除以 2 再开方。"""
    import cv2
    H = round(S.shape[1] / 2); full = np.concatenate([S, np.broadcast_to(S[-1:].mean(1, keepdims=True), (H - len(S), S.shape[1], 3))]); a = cv2.resize(full.astype(np.float32), (w, w // 2), interpolation=cv2.INTER_AREA); el = (.5 - (np.arange(w // 2) + .5) / (w // 2)) * 180; az = (np.arange(w) + .5) / w * 2 * np.pi; wall = ss(.15, .75, -np.sin(az))[None] * ss(75, 45, el)[:, None]; g = (np.array([.30, .36, .47] if inner else [.10, .10, .125]) * (.75 + .5 * ss(-30, 40, el))[:, None])[:, None]; a = a * (1 if inner else 1.25) * (1 - wall[..., None]) + g * wall[..., None]; return np.sqrt(np.clip(a / 2, 0, 1))


if __name__ == '__main__':
    t = time.time(); want = sys.argv[1].split(',') if len(sys.argv) > 1 else ['石板', '银', '白石', '细格', '天']; put = lambda n, a: (Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{STAGE}/{n}.png'), print(n, a.shape, round(time.time() - t, 1), 's', flush=True))
    if '石板' in want: put('纹_石板', slab())
    if '银' in want: put('纹_银', silver())
    if '白石' in want: put('纹_白石', marble())
    if '细格' in want: put('图_风廊_细格', fine())
    if '天' in want: S = sky(); g = np.random.default_rng(1).random(S.shape[:2] + (1,), np.float32) / 255 - .002; put('图_风廊_天', srgb(np.clip(S, 0, 1)) + g); put('图_风廊_四周', around(S))
