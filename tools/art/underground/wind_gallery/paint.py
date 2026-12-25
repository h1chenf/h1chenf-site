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
    W, T = 7.0, 14.0; h = W / w; s = lace.Sheet(W, 0, T, h, 0); [s.bar(P, r * 1.7, .12) for P, r in lace.fine(W, T)]; D = s.D[:w, :2 * w]; a = np.clip(.5 - D / h, 0, 1); q = gaussian_filter(np.sqrt(np.clip(-D, 0, .04)) * .22, 1.2, mode='wrap'); gx, gz = np.gradient(q, h); r = lambda x: np.clip(x * .5 + .5, 0, 1); im = np.dstack([r(-gx * 1.4), r(-gz * 1.4), np.clip(.55 + q * 14, 0, 1), a]); return im.transpose(1, 0, 2)[::-1]


def clouds():
    """用户那张图上的天，把塔、圆台、线都抠掉。返回 (图 uint8 BGR, 哪些地方是天 0..1)。圆台、冠、两把线后头的空着，留给 sky 去补。"""
    import cv2
    a = cv2.imread(p.REF); H, W = a.shape[:2]
    def poly(*P): m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.array(P, np.int32)], 1); return m > 0
    solid = poly((0, 0), (962, 0), (952, 28), (926, 70), (910, 110), (893, 150), (877, 200), (863, 240), (853, 280), (845, 330), (843, 372), (0, 372)) | poly((0, 360), (840, 330), (945, 340), (948, 300), (1184, 282), (1190, 322), (1156, 362), (1134, 376), (966, 398), (944, 430), (924, 450), (890, 474), (886, 520), (910, 560), (910, 600), (915, 640), (960, 645), (968, 690), (964, 768), (0, 768)) | poly((700, 560), (965, 730), (1006, 768), (700, 768)) | poly((946, 0), (1020, 0), (1016, 32), (1004, 52), (962, 54), (950, 30)) | poly((1018, 706), (1106, 702), (1108, 768), (1018, 768))
    solid |= poly((950, 40), (1012, 40), (1160, 300), (930, 325)) | poly((948, 360), (1152, 360), (1102, 724), (1026, 724)); thin = np.zeros((H, W), np.uint8)
    for x0, y0, x1, y1 in ((1180, 320, 1344, 392), (1130, 378, 1344, 420), (868, 200, 1160, 302), (850, 285, 950, 322), (897, 30, 897, 330), (905, 30, 905, 330), (925, 60, 921, 330), (960, 395, 960, 640), (915, 380, 1010, 768), (1060, 520, 1240, 670), (1140, 380, 1344, 420)): cv2.line(thin, (x0, y0), (x1, y1), 1, 9)
    a = np.where(thin[..., None] > 0, cv2.medianBlur(a, 15), a); return a, cv2.GaussianBlur(cv2.erode((~solid).astype(np.uint8), np.ones((9, 9))).astype(np.float32), (0, 0), 3)
def sky():
    """天。正前方那一块就是用户图上的云（clouds），别的方向接上旧的那张算出来的云海（天.png，正前方在最左边一列）：接缝两边先调成一样亮、一样的颜色。地平线上有一层白雾，往塔墙那边淡下去。返回 (高, 宽, 3) 线性，只留往下 60 度以上。"""
    import cv2
    S = lin(np.asarray(Image.open(OLD_SKY).convert('RGB')).astype(np.float32) / 255).astype(np.float32); H, W = S.shape[:2]; el = (.5 - (np.arange(H) + .5) / H) * 180; az = (np.arange(W) + .5) / W * 2 * np.pi; pale = lin(np.array([226, 231, 240]) / 255.); f = .20 + .50 * np.exp(-(np.maximum(el, 0) / 9) ** 1.2) * (el > 0) + .46 * np.exp(-(np.maximum(-el, 0) / 7) ** 1.1) * (el <= 0); left = ss(.1, .8, -np.sin(az)); m = np.clip(f[:, None] + .34 * left[None] * np.exp(-np.maximum(el, 0) / 60)[:, None], 0, .9)[..., None]; S = (S * (1 - m) + pale * m).astype(np.float32); n = int(H * (.5 + 60 / 180)); S = S[:n]
    a, w = clouds(); a = lin(a[..., ::-1].astype(np.float32) / 255).astype(np.float32); w[[0, -1]] = 0; w[:, [0, -1]] = 0; edge = np.minimum.reduce(np.meshgrid(np.minimum(np.arange(p.W), p.W - 1 - np.arange(p.W)), np.minimum(np.arange(p.H), p.H - 1 - np.arange(p.H)))); w = w * ss(0, 46, edge); e = np.radians(el[:n])[:, None]; D = np.stack([np.sin(az)[None] * np.cos(e), np.cos(az)[None] * np.cos(e), np.broadcast_to(np.sin(e), (n, W))], -1); z = D @ p.FWD; ok = z > .2; u = np.where(ok, p.W / 2 + p.F * D[..., 0] / np.maximum(z, .2), -9).astype(np.float32); v = np.where(ok, p.H / 2 - p.F * (D @ p.UP3) / np.maximum(z, .2), -9).astype(np.float32); G = cv2.remap(a, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); M = cv2.remap(w.astype(np.float32), u, v, cv2.INTER_LINEAR, borderValue=0) * ok
    roll = lambda x: np.roll(x, W // 2, 1); G, M, T = roll(G), roll(M.astype(np.float32)), roll(S); q_ = 8; sm = lambda x: cv2.resize(x, (W // q_, n // q_), interpolation=cv2.INTER_AREA); d, k_ = sm((G - T) * M[..., None]), sm(M); O = np.zeros_like(d)          # 两边差多少：从远处的大概慢慢换成近处的准数
    for s in (60, 30, 14, 6, 2.5): num, den = cv2.GaussianBlur(d, (0, 0), s), cv2.GaussianBlur(k_, (0, 0), s); O = O + (num / np.maximum(den, 1e-4)[..., None] - O) * np.clip(den * (1.6 if s > 30 else 4), 0, 1)[..., None]
    T = np.clip(T + cv2.resize(O, (W, n), interpolation=cv2.INTER_CUBIC), 0, 1); b = srgb(T @ np.array([.2126, .7152, .0722], np.float32)); q = b * .93; near = cv2.distanceTransform((sm(M) < .5).astype(np.uint8), cv2.DIST_L2, 5) * q_ * 180 / H; dim = ss(0, 26, cv2.resize(near, (W, n), interpolation=cv2.INTER_LINEAR)); T = T * (1 + (lin(np.where(q > .80, .80 + (q - .80) * .60, q)) / np.maximum(lin(b), 1e-6) - 1) * dim)[..., None]          # 他图外头的云收着点亮，不许过 8.8 格：留给刀光。离开他图二十来度慢慢收，免得看出一道边
    return roll(np.clip(T * (1 - M[..., None]) + G * M[..., None], 0, 1))
def around(S, w=512, inner=False):
    """反光用的四周一圈：天糊小，左手边换成塔墙的灰（不然背着天的面也映出一片亮云）；inner：左手边是塔里头那团蓝灰的雾，打光用。存的是除以 2 再开方。"""
    import cv2
    H = round(S.shape[1] / 2); full = np.concatenate([S, np.broadcast_to(S[-1:].mean(1, keepdims=True), (H - len(S), S.shape[1], 3))]); a = cv2.resize(full.astype(np.float32), (w, w // 2), interpolation=cv2.INTER_AREA); a = a if inner else a * .35 + (a @ np.array([.2126, .7152, .0722], np.float32))[..., None] * .65 * np.array([.985, .985, 1.04], np.float32); el = (.5 - (np.arange(w // 2) + .5) / (w // 2)) * 180; az = (np.arange(w) + .5) / w * 2 * np.pi; wall = ss(.15, .75, -np.sin(az))[None] * ss(75, 45, el)[:, None]; g = (np.array([.30, .36, .47] if inner else [.10, .10, .125]) * (.75 + .5 * ss(-30, 40, el))[:, None])[:, None]; a = a * (1 if inner else 1.25) * (1 - wall[..., None]) + g * wall[..., None]; return np.sqrt(np.clip(a / 2, 0, 1))


if __name__ == '__main__':
    t = time.time(); want = sys.argv[1].split(',') if len(sys.argv) > 1 else ['石板', '银', '白石', '细格', '天']; put = lambda n, a: (Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{STAGE}/{n}.png'), print(n, a.shape, round(time.time() - t, 1), 's', flush=True))
    if '石板' in want: put('纹_石板', slab())
    if '银' in want: put('纹_银', silver())
    if '白石' in want: put('纹_白石', marble())
    if '细格' in want: put('图_风廊_细格', fine())
    if '天' in want: S = sky(); g = np.random.default_rng(1).random(S.shape[:2] + (1,), np.float32) / 255 - .002; put('图_风廊_天', srgb(np.clip(S, 0, 1)) + g); put('图_风廊_四周', around(S))
