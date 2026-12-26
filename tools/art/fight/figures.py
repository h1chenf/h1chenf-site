"""在 paint.py 画好的屋子上画人和鹤，和这一格该有的颜色。人和鹤按两倍密画在他们待的那一小块上，再缩回去，边才干净。
用法：figures.py（先跑 layers.py、paint.py）。FIGHT_TICK=084 是架住那一格（打.png），056 是鹤要刺过来、嘴尖先亮一下那一格（亮.png）"""
import numpy as np, cv2, cam, layers
from paint import A, H, INK, W, blur, draw, gl, ids, lift, lay, n, noise, of, paper, per, rgb, save, say, smooth, ss, tint, xx, yy
from common import _lic
B = dict(np.load(f'{layers.OUT}/身_{cam.TICK}.npz', allow_pickle=False)); bn = [str(q) for q in B['名']]; h2, w2 = B['有'].shape; is_ = lambda *k: B['有'] & np.isin(B['样'], [i for i, q in enumerate(bn) if any(j in q for j in k)]); man, bird = is_('人_'), is_('鹤')
BX, BY = layers.BOX[:2]; HIT = np.float32([1638, 1214]); FLOOR = 1508          # 火星从哪儿炸开：手前头、刀根那儿；脚底在哪一行
TIP = cam.view(np.array([-1.273, 0, 0.]))[:2].astype(np.float32)          # 嘴尖插进地里那一点
FIRE = np.stack([rgb(q) for q in ('fff6dc', 'ffdf8e', 'ffb03c', 'f27a24', 'cf4a1c', '8c2413')])          # 从最烫到快灭
def ramp(t): t = np.clip(np.asarray(t, np.float32), 0, 1) * (len(FIRE) - 1); i = np.minimum(t.astype(int), len(FIRE) - 2); f = (t - i)[..., None]; return FIRE[i] * (1 - f) + FIRE[i + 1] * f
def over(a, m, c): return a + (c - a) * m[..., None]
def two(a): return cv2.resize(a[BY:BY + h2 // 2, BX:BX + w2 // 2], (w2, h2), interpolation=cv2.INTER_CUBIC)
def back(img, a): img[BY:BY + h2 // 2, BX:BX + w2 // 2] = cv2.resize(a, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA); return img
def reach(a): return np.interp(np.degrees(a) % 360, (0, 40, 80, 115, 150, 190, 230, 270, 320, 360), (1.10, 1.40, 1.02, .82, .66, .52, .45, .52, .90, 1.10))          # 火星朝哪边炸得远：往右上最远，人背后最近


# ---------- 颜色：火照到哪儿，哪儿才有 ----------
def mist(img):
    """雾里一圈往外炸的色粉：底下几大笔抹开的，上头一根根干的。"""
    g = np.random.default_rng(77); free = (~of('石_台', '石_板', '崖', '瓦', '脊', '木') & (yy < 1345)).astype(np.float32); pal = np.stack([rgb(c) for c in ('ffe9ae', 'ffcf72', 'fba94e', 'f0843c', 'e3744a', 'd98a72', 'b86a62')])
    for k, wd, lg, ps, al, on, sf, r0, r1 in ((85, (14, 34), (90, 230), .62, .42, smooth, .5, 20, 330), (330, (2.2, 6.5), (30, 120), .74, .92, paper, .20, 46, 400)):
        a = g.uniform(0, 2 * np.pi, k); a = np.where((np.degrees(a) > 170) & (g.random(k) < .45), np.radians(g.uniform(-40, 110, k)), a); q = g.beta(1.05, 1.9, k); r = (r0 + (r1 - r0) * q) * reach(a); l = g.uniform(*lg, k) * (.55 + .7 * q); c, s = np.cos(a), -np.sin(a); i = np.clip(q * 6.4 + g.normal(0, .7, k), 0, 6).astype(int); o = np.argsort(-q)
        lay(img, on, free, x0=(HIT[0] + c * (r - l / 2))[o], y0=(HIT[1] + s * (r - l / 2))[o], x1=(HIT[0] + c * (r + l / 2))[o], y1=(HIT[1] + s * (r + l / 2))[o], col=(pal[i] * np.interp(q, (0, 1), (1.0, .66))[:, None])[o], wide=g.uniform(*wd, k), press=(ps * np.interp(q, (0, .5, 1), (1.05, .78, .42)) * g.uniform(.8, 1.15, k))[o], soft=sf, alpha=al * np.interp(q, (0, 1), (1.0, .55))[o], head=.25, tail=.6, streak=.28, cell=2.2 if on is paper else 5.0, bend=g.normal(0, 5, k))
    return img
def stones(img):
    """石板一块一个颜色，越近越满，边上一道道地换；湿的地方映着一道金。"""
    g = np.random.default_rng(31); top = of('石_板') & (n[..., 2] > .5); E = lift(np.load(f'{layers.OUT}/火_房.npy'), ids)[..., 0]; d = np.hypot((xx - 1668) / 206, (yy - 1470) / 206 * 4.2); e = np.exp(-(d / 1.75) ** 2) * ss(.0, .25, E); own = np.stack([rgb(c) for c in ('d79c4c', 'e0bd84', 'b8623a', 'a67a48', 'cf8f45', '6f8f9e', 'dcb478', 'c0683e', '8d8f55', 'b0804a')])[(per(np.where(top, ids, 0), 19) * 9.999).astype(int)]; v = img[..., 1]; form = np.clip(v / np.maximum(blur(v, 14), .02), .35, 1.7)
    streak = _lic(noise(2.4, 33), np.broadcast_to(np.float32([1, 0]), (H, W, 2)), 46) * .8; on = ss(-.16, .16, e * 1.7 - .46 + .30 * streak) * ss(.03, .12, e) * top; img = over(img, on * .94, own * rgb('ffeccc') ** .5 * ((.16 + 1.0 * e) * form * (1 + .12 * streak))[..., None])
    k = 210; y = g.uniform(1340, 1552, k); x = HIT[0] + 14 + g.normal(0, 1, k) * (16 + .26 * (y - 1340)); l = g.uniform(24, 110, k) * np.interp(y, (1340, 1552), (.6, 1.1)); q = np.abs(x - HIT[0] - 14) / 70; return lay(img, paper, top.astype(np.float32), x0=x - l / 2, y0=y, x1=x + l / 2, y1=y, col=np.stack([rgb('fff0c0'), rgb('ffcf74'), rgb('f59a44')])[np.clip(q * 2.4 + g.normal(0, .5, k), 0, 2).astype(int)], wide=np.interp(y, (1340, 1552), (1.6, 5.0)) * g.uniform(.6, 1.4, k), press=np.clip(.86 - .5 * q, .2, 1), soft=.2, alpha=.85, head=.35, tail=.35, streak=.25, cell=2.2)
def lacquer(img):
    """中间那根柱子，火光够得着的一截露出旧朱漆。"""
    g = np.random.default_rng(32); k = 120; x, y = g.uniform(1846, 1890, k), g.normal(1190, 110, k); e = np.exp(-((y - 1205) / 130) ** 2) * np.interp(x, (1846, 1890), (1.0, .55)); l = g.uniform(30, 120, k); return lay(img, paper, of('朱_柱').astype(np.float32), x0=x, y0=y - l / 2, x1=x + g.normal(0, 1.5, k), y1=y + l / 2, col=np.where(g.random(k)[:, None] < .3, rgb('e08a4a'), rgb('b8432a')) * (.30 + .8 * e[:, None]), wide=g.uniform(2, 6, k), press=.08 + .62 * e, soft=.16, alpha=.85, streak=.3, cell=2.2)


# ---------- 火星，地上那一下 ----------
def star(img):
    """架住的那一下：一团白金色，几根长短不齐的芒。"""
    g = np.random.default_rng(3); cx, cy = HIT; R = []
    for a, l, w in ((99, 170, 7), (64, 100, 5.5), (30, 200, 8), (6, 92, 5), (-20, 150, 6), (-55, 86, 5), (-82, 118, 6.5), (128, 66, 4.5), (158, 52, 4), (-128, 52, 4), (46, 66, 4), (-6, 58, 4), (80, 62, 4)): a = np.radians(a + g.normal(0, 3)); s = np.linspace(0, 1, 12); R.append((np.c_[cx + np.cos(a) * l * s, cy - np.sin(a) * l * s + 5 * g.normal() * s * (1 - s)], w * (1 - s) ** 1.3 + .5))
    a = np.maximum(draw(R), ss(1.15, .75, np.hypot((xx - cx) / 22, (yy - cy) / 28) + .16 * noise(14, 91))); img = img + (rgb('ff9a3c') * .50 * gl(cx, cy, 58, 62)[..., None] + rgb('ffb45a') * .16 * gl(cx, cy, 150, 150)[..., None]); img = over(img, blur(a, 3) * .75, rgb('ffc860') * 1.1); return over(img, a, rgb('fff4d2') * 1.25)
def sparks(img, k, seed, wide=1.0):
    """火星从碰上的那一点飞出去，受着重力往下弯；头亮、尾巴红。"""
    g = np.random.default_rng(seed); u = g.random(k); a = np.radians(np.where(u < .50, g.normal(40, 24, k), np.where(u < .84, g.normal(-42, 22, k), g.normal(105, 16, k)))); v = np.minimum(g.gamma(3.4, 1.7, k) + 1.2, 12.5); t = g.uniform(.05, .20, k); dt = g.uniform(.012, .034, k); bins = {}
    for i in range(k):
        s = np.linspace(max(t[i] - dt[i], 0), t[i], 10); x = v[i] * np.cos(a[i]) * s * reach(a[i:i + 1])[0] ** .5; z = v[i] * np.sin(a[i]) * s - 14 * s * s; X = np.c_[HIT[0] + x * 206, HIT[1] - z * 206]; low = X[:, 1] > FLOOR; X[low, 1] = FLOOR - (X[low, 1] - FLOOR) * .45; w = np.linspace(.15, 1, 10) ** 1.4 * g.uniform(1.4, 3.3) * wide; heat = np.clip(t[i] / .20 * .55 + g.normal(.05, .10), 0, .8)
        for j, (p, q) in enumerate(((0, 4), (3, 8), (7, 10))): bins.setdefault(int(np.clip(heat + .34 - .17 * j, 0, .999) * 6), []).append((X[p:q], w[p:q]))
    for b in sorted(bins, reverse=True): m = draw(bins[b]); c = ramp((b + .5) / 6); img = over(img, m, c * 1.25) + (.30 * blur(m, 6))[..., None] * c
    return img
def scrape(img):
    """嘴从刀上滑下去，一路刮出来的几粒。"""
    g = np.random.default_rng(18); k = 11; s = np.linspace(.16, .88, k); P = np.outer((1 - s) ** 2, HIT + [10, 14]) + np.outer(2 * s * (1 - s), [1742, 1372]) + np.outer(s ** 2, TIP + [6, -14]) + np.c_[g.normal(0, 17, k), g.normal(0, 6, k)]; b = np.radians(g.normal(-78, 26, k)); l = g.uniform(5, 20, k); m = draw([(np.stack([q - np.float32([np.cos(c), -np.sin(c)]) * j, q]), [.5, g.uniform(1.6, 3.0)]) for q, c, j in zip(P, b, l)]); return over(img, m, rgb('ffd078') * 1.2) + (.3 * blur(m, 6))[..., None] * rgb('ff9a3c')
def stuck(img):
    """嘴插进石头：石板裂开几道，灰扬起来一点，墨往两边溅开，几粒碎石飞起来。"""
    g = np.random.default_rng(14); x, y = TIP; k = 30; s = np.where(np.arange(k) % 2, 1, -1); a = x + s * g.uniform(4, 60, k); img = lay(img, smooth, x0=a, y0=y - g.uniform(0, 8, k), x1=a + s * g.uniform(40, 130, k), y1=y - g.uniform(4, 40, k), col=rgb('efe2c4') * .75, wide=g.uniform(5, 15, k), press=.55, soft=.5, alpha=.34, head=.3, tail=.6, streak=.4, cell=3.0, bend=s * -6); L = []
    for b, l in ((4, 150), (28, 92), (152, 104), (178, 136), (202, 74), (338, 88)):          # 裂缝：一折一折的，贴着地
        b = np.radians(b); s = np.r_[0, np.sort(g.uniform(.12, .95, 4)), 1]; q = np.r_[0, g.normal(0, 7, 4), 0]; L.append((np.c_[x + np.cos(b) * l * s, y + 2 + (np.sin(b) * l * s + q) * .22], np.linspace(3.4, .5, 6)))
        if l > 90: j = L[-1][0][2]; c = b + g.choice((-1, 1)) * .8; L.append((np.stack([j, j + np.float32([np.cos(c) * 34, np.sin(c) * 34 * .25])]), [1.7, .5]))
    img = over(img, draw(L) * .9, INK * .8); D = []; t = np.arctan2((yy - y - 2) / .20, xx - x); a = np.linspace(-np.pi, np.pi, 41); r = 26 + 74 * g.beta(.8, 2.6, 41); r[-1] = r[0]; rr = np.hypot(xx - x, (yy - y - 2) / .20); img = over(img, ss(3, -3, rr - np.interp(t, a, r)) * .97, INK * .7)          # 一摊溅开的墨，贴着地
    for _ in range(52): b = np.radians(np.where(g.random() < .5, g.normal(140, 17), g.normal(44, 17))); q = 10 + 105 * g.beta(1.1, 2.6); c = np.float32([x + np.cos(b) * q, y - np.sin(b) * q * .85]); r = g.uniform(1.0, 4.4) * (1.15 - q / 150); l = r * g.uniform(.5, 4.0); D.append((np.stack([c - np.float32([np.cos(b), -np.sin(b)]) * l, c]), [r * .35, r]))          # 往两边飞的墨点子
    img = over(img, draw(D), INK * .7); m = np.zeros((H, W), np.uint8); lit_ = np.zeros((H, W), np.uint8)          # 碎石：朝着火星那一面是亮的
    for _ in range(11): c = np.float32([x + g.normal(0, 62), y - 6 - g.gamma(1.6, 17)]); r = g.uniform(3.5, 8.5); b = np.sort(g.uniform(0, 2 * np.pi, 5)); P = c + r * np.c_[np.cos(b), .8 * np.sin(b)]; cv2.fillPoly(m, [(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); P = c + [-r * .1, -r * .3] + .55 * (P - c); cv2.fillPoly(lit_, [(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return over(over(img, m / np.float32(255), INK), lit_ / np.float32(255), rgb('d9a35c'))
def pool(img, ink, feet):
    """脚底下：鹤腿淌下来的墨，人踩着的湿印子，都贴着地。"""
    for x, y, a, b, k in [(x, 1512, a, 7.5, .97) for x, a in ink] + [(x, 1513, 50, 5, .86) for x in feet]: r = np.hypot((xx - x) / a, (yy - y) / b) + .24 * noise(30, int(x), 2, stretch=3.0); img = over(img, ss(1.08, .86, r) * k, INK * .85)
    for x, a, k in [(x, 12, .5) for x, _ in ink] + [(x, 25, .55) for x in feet]: img = over(img, k * np.exp(-((xx - x - 4 * noise(9, 7)) / a) ** 2) * ss(1513, 1521, yy) * ss(1553, 1530, yy), INK)
    return img


# ---------- 人和鹤 ----------
def warm():
    """火星照在身上多少：离得近、朝着它的那几面。"""
    d = np.linalg.norm(B['在'] - layers.CLASH, axis=-1); return B['火'] / (1 + (d / .42) ** 2) * B['有']
def along(m):          # 身上每个点的长轴在画面上朝哪边；身外头的跟最近的那一点走
    q = np.where(m[..., None], B['在'], 0).astype(np.float64); d = (cam.view(q + B['顺'] * 1e-3)[..., :2] - cam.view(q)[..., :2]).astype(np.float32); d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9); _, lab = cv2.distanceTransformWithLabels((~m).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); at = np.zeros((lab.max() + 1, 2), np.float32); at[lab[m]] = d[m]; return at[lab]
def crane(a, E=0):
    """鹤：比人淡一档的墨。整块先站住，边上一丝丝顺着身子岔出去，外头洇开一圈，里头漏几道飞白。"""
    D = along(bird); hair = lambda l, k, c: _lic(noise(c, k, h=h2, w=w2), D, l) * .8; s, s2 = hair(30, 41, 3.0), hair(70, 42, 3.4); inside = cv2.distanceTransform(bird.astype(np.uint8), cv2.DIST_L2, 5); outside = cv2.distanceTransform((~bird).astype(np.uint8), cv2.DIST_L2, 5); sd = inside - outside
    halo = np.exp(-outside / 9) * (.42 + .30 * np.clip(s2, -1, 1)); a = over(a, np.clip(halo, 0, 1) * ~bird, rgb('1d1b1b')); leg = ss(1330, 1400, BY + np.arange(h2)[:, None] / 2) * (BX + np.arange(w2)[None] / 2 > 1930); body = ss(-1.2, 1.2, sd + 4.6 + (6.0 - 4.5 * leg) * np.clip(s - .70, 0, 2) ** 1.5); a = over(a, body, rgb('121011')); a = over(a, ss(1.05, 1.7, s2) * ss(4, 10, inside) * .34, rgb('77706a'))
    d = np.linalg.norm(B['在'] - layers.CLASH, axis=-1); t = B['火'] * bird / (1 + (d / .75) ** 2) * ss(8, 2, inside) * (np.ndim(E) > 0); return over(a, ss(.10, .24, t) * .92, ramp(np.clip(.95 - 1.5 * t, .15, 1)) * .85)
def strands(img, tails):
    """鹤往前扎，墨往后甩：头后、肩、胯上几缕长的。"""
    g = np.random.default_rng(23); L = []
    for x, y, l, up, k in tails:
        for _ in range(k): q = l * g.uniform(.45, 1.15); r = up * g.uniform(.3, 1.6); b = np.c_[x + g.normal(0, 6) + q * np.linspace(0, 1, 14), y + g.normal(0, 5) - r * np.sin(np.linspace(0, 1, 14) * np.pi * g.uniform(.45, .85))]; L.append((b, g.uniform(2.0, 4.2) * (1 - np.linspace(0, 1, 14)) ** .9 + .35))
    return over(img, draw(L), rgb('121011'))
def drips(img, at):
    g = np.random.default_rng(2); L = []          # 身子底下往下滴的墨
    for x, y, l in at: s = np.linspace(0, 1, 9); L.append((np.c_[x + g.normal(0, .7, 9).cumsum(), y + l * s], np.r_[np.linspace(3.4, .7, 7), 1.8, 2.4]))
    return over(img, draw(L), rgb('121011'))
def hero(a, E=0):
    """人：全画面最黑、边最利的一块；只有朝着火星的那几面沾上一点暖。"""
    a = over(a, cv2.GaussianBlur(man.astype(np.float32), (0, 0), .7), rgb('070607')); t = E * man * ~is_('blade', 'guard', 'hilt'); t = np.where(is_('skin') & (B['在'][..., 0] > -1.75), 0, t); inside = cv2.distanceTransform(man.astype(np.uint8), cv2.DIST_L2, 5); t = t * (.62 + .38 * ss(16, 5, inside)); a = over(a, ss(.12, .26, t) * .92, ramp(np.clip(1.04 - 1.4 * t, .12, 1)) * .85); up = np.clip((HIT[1] - (BY + np.arange(h2)[:, None] / 2)) / 200, 0, 1); return over(a, is_('blade_edge') * (.95 - .55 * up).astype(np.float32), rgb('ffe9bc') * (1 - .45 * up)[..., None]) if np.ndim(E) else over(a, is_('blade_edge') * np.float32(.5), rgb('b9b2a4'))
def blood(img):          # 左上角三滴血，照游戏里现在的样子和位置
    for i in range(3): c = np.float32([2 * (48 + 39 * i), 128]); k = np.linspace(-.55, np.pi + .55, 19); P = np.r_[[c + [0, -54.6]], c + 26 * np.c_[np.cos(k), np.sin(k)]]; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); img = over(img, m / 255 * (.66 + .22 * (paper < .72)).astype(np.float32), rgb('dcdcd4'))
    return img
def glint(img):
    """要刺过来：嘴尖先亮一下。颜色就这么一点，雾和湿地上沾着一点点。"""
    g = np.random.default_rng(41); x, y = cam.view(np.array([cam.SHOT['tip'][0], 0, cam.SHOT['tip'][1]]))[:2] - [4, 0]; k = 90; a = g.uniform(0, 2 * np.pi, k); r = 14 + 74 * g.beta(1.0, 2.2, k); l = g.uniform(12, 40, k); c, s = np.cos(a), np.sin(a); q = (r - 14) / 74; img = img + (rgb('ffb85a') - img) * (.42 * gl(x, y, 46, 46))[..., None]; lay(img, paper, x0=x + c * r, y0=y + s * r, x1=x + c * (r + l), y1=y + s * (r + l), col=np.stack([rgb('ffe39a'), rgb('ffc860'), rgb('f2943e')])[np.clip(q * 3 + g.normal(0, .4, k), 0, 2).astype(int)], wide=g.uniform(2, 4.5, k), press=.75 - .4 * q, soft=.2, alpha=.85, head=.2, tail=.6, streak=.25, cell=2.0)
    m = 26; v = g.uniform(1345, 1545, m); w = x + g.normal(0, 13, m); l = g.uniform(14, 52, m); lay(img, paper, x0=w - l / 2, y0=v, x1=w + l / 2, y1=v, col=np.repeat(rgb('f5b85c')[None], m, 0), wide=g.uniform(1.4, 3.2, m), press=.62, soft=.2, alpha=.7, head=.35, tail=.35, streak=.2, cell=2.0); R = []
    for b, l, w in ((90, 100, 7), (-90, 92, 7), (0, 60, 5), (180, 132, 7), (45, 26, 3), (135, 30, 3), (-45, 26, 3), (-135, 30, 3)): b = np.radians(b + g.normal(0, 1.5)); s = np.linspace(0, 1, 12); R.append((np.c_[x + np.cos(b) * l * s, y - np.sin(b) * l * s], w * (1 - s) ** 1.6 + .5))
    a = np.maximum(draw(R), ss(12, 8, np.hypot(xx - x, yy - y) + 2 * noise(9, 92))); return over(over(img, blur(a, 3) * .7, rgb('ffc04e')), a, rgb('ffe9a8') * 1.15)
def parry(img):
    """架住：火星炸开，照到哪儿哪儿有颜色。"""
    E = warm(); img = stones(lacquer(mist(img))); say('颜色'); img = stuck(pool(img, ((2050, 130), (2314, 104)), (1500, 1566))); img = sparks(star(img), 96, 5); say('火星'); img = strands(img, ((1838, 1345, 150, 34, 5), (1905, 1292, 120, 40, 3), (1968, 1236, 210, 44, 6), (2110, 1238, 190, 30, 5), (2292, 1300, 120, 26, 3), (2052, 1490, 70, 34, 2), (2318, 1488, 76, 30, 2))); img = back(img, crane(two(img), E)); img = drips(img, ((2014, 1262, 92), (2040, 1288, 48), (2072, 1300, 124), (2104, 1284, 62), (1944, 1262, 40), (1832, 1392, 34), (1850, 1386, 60), (2220, 1258, 44))); img = back(img, hero(two(img), E)); return sparks(scrape(img), 14, 6, .8)
def ready(img):
    """还没碰上：屋里全是黑白灰，只有鹤的嘴尖亮了一点。"""
    img = pool(img, ((2142, 96), (2262, 80)), (1572, 1610)); img = strands(img, ((2196, 1190, 70, 20, 4), (2092, 1284, 80, 22, 2), (2412, 1392, 60, 18, 2))); img = back(img, crane(two(img), 0)); img = drips(img, ((2150, 1210, 46), (2132, 1212, 28), (2094, 1300, 70), (2118, 1306, 40), (2236, 1348, 52))); return glint(back(img, hero(two(img), 0)))


if __name__ == '__main__': f, name = dict([('084', (parry, '打')), ('056', (ready, '亮'))])[cam.TICK]; save(blood(f(tint(np.load(f'{layers.OUT}/静.npy').astype(np.float32)))), name)
