"""人和裁缝站上去打：在 paint.py 画好的戏台上，画主角架住她那一刺的那一格。火星照到哪儿，哪儿才有颜色。
用法：figures.py      出 FIGHT_WORK/画/架住.png。先跑 paint.py 和 bodies.py"""
from paint import *
from common import _lic
from bodies import BOX, CLASH
B = dict(np.load(f'{layers.OUT}/身.npz', allow_pickle=False)); bn = [str(q) for q in B['名']]; h2, w2 = B['有'].shape; BX, BY = BOX[:2]; is_ = lambda *k: B['有'] & np.isin(B['样'], [i for i, q in enumerate(bn) if any(j in q for j in k)]); man, she = is_('人_'), is_('她_')
HIT = at(*CLASH).astype(np.float32); FEET = 1814; PPM = 202.5          # 火星从哪儿炸开；脚底在哪一行；一米多少像素
FIRE = np.stack([rgb(q) for q in ('fff6dc', 'ffdf8e', 'ffb03c', 'f27a24', 'cf4a1c', '8c2413')])          # 从最烫到快灭
_f = np.load(f'{layers.OUT}/火.npz'); GLOW = lift(_f['火'], ids)[..., 0]; COLD = np.linalg.norm(p - CLASH, axis=-1)          # 火星照到台上哪儿；离火星几米
def ramp(t): t = np.clip(np.asarray(t, np.float32), 0, 1) * (len(FIRE) - 1); i = np.minimum(t.astype(int), len(FIRE) - 2); f = (t - i)[..., None]; return FIRE[i] * (1 - f) + FIRE[i + 1] * f
def over(a, m, c): return a + (c - a) * m[..., None]
def two(a): return cv2.resize(a[BY:BY + h2 // 2, BX:BX + w2 // 2], (w2, h2), interpolation=cv2.INTER_CUBIC)
def back(img, a): img[BY:BY + h2 // 2, BX:BX + w2 // 2] = cv2.resize(a, (w2 // 2, h2 // 2), interpolation=cv2.INTER_AREA); return img
def reach(a): return np.interp(np.degrees(a) % 360, (0, 40, 80, 115, 150, 190, 230, 270, 320, 360), (.98, 1.30, 1.36, 1.10, .74, .56, .50, .58, .84, .98))          # 火星朝哪边炸得远：往上最远，人背后最近


# ---------- 颜色：火照到哪儿，哪儿才有 ----------
def mist(img):
    """雾里一圈往外炸的色粉：底下几大笔抹开的，上头一根根干的。"""
    g = np.random.default_rng(77); free = ((~hit | of('石', '窗', '铅', '黑_旧', '黑_后')) & (yy < 1668)).astype(np.float32); pal = np.stack([rgb(c) for c in ('ffe9ae', 'ffcf72', 'fba94e', 'f0843c', 'e3744a', 'd98a72', 'b86a62')])
    for k, wd, lg, ps, al, on, sf, r0, r1 in ((85, (14, 34), (90, 230), .62, .42, smooth, .5, 20, 330), (330, (2.2, 6.5), (30, 120), .74, .92, paper, .20, 46, 400)):
        a = g.uniform(0, 2 * np.pi, k); a = np.where((np.degrees(a) > 170) & (g.random(k) < .45), np.radians(g.uniform(-30, 130, k)), a); q = g.beta(1.05, 1.9, k); r = (r0 + (r1 - r0) * q) * reach(a); l = g.uniform(*lg, k) * (.55 + .7 * q); c, s = np.cos(a), -np.sin(a); i = np.clip(q * 6.4 + g.normal(0, .7, k), 0, 6).astype(int); o = np.argsort(-q)
        lay(img, on, free, x0=(HIT[0] + c * (r - l / 2))[o], y0=(HIT[1] + s * (r - l / 2))[o], x1=(HIT[0] + c * (r + l / 2))[o], y1=(HIT[1] + s * (r + l / 2))[o], col=(pal[i] * np.interp(q, (0, 1), (1.0, .66))[:, None])[o], wide=g.uniform(*wd, k), press=(ps * np.interp(q, (0, .5, 1), (1.05, .78, .42)) * g.uniform(.8, 1.15, k))[o], soft=sf, alpha=al * np.interp(q, (0, 1), (1.0, .55))[o], head=.25, tail=.6, streak=.28, cell=2.2 if on is paper else 5.0, bend=g.normal(0, 5, k))
    return img
DYE = {'A': 'c07a24', 'B': '9c1d20', 'C': '2a568c', '3': 'b4502a'}          # 几件衣裳原来是什么颜色
def dyed(img):
    """头顶上挂着的衣裳：本来都是灰的，火星照着的那几面露出自己的颜色；离得远的还是灰的。"""
    g = np.random.default_rng(79); v = img[..., 1]; form = np.clip(v / np.maximum(blur(v, 9), .012), .25, 1.7)
    for c, far_, k, hot in (('A', 2.7, 420, .30), ('B', 6.0, 620, .16), ('C', 2.7, 300, .05), ('3', 1.2, 160, .25)):
        q = of('白_裙' + c); low = np.interp(yy, (HIT[1] - 760, HIT[1] - 60), (.10, 1.0)); e = np.where(q, np.clip(GLOW * 1.25, 0, 1) ** 1.1 * low * np.clip(far_ / np.maximum(COLD, 1) ** 1.05, 0, 1.0), 0).astype(np.float32); own = rgb(DYE[c]); img = over(img, np.clip(e * 1.25, 0, .95), own * ((.18 + 1.05 * e) * form)[..., None]); S, C = along(D, ids, e ** 1.3, k, (24, 190), g)
        if len(S): t = e[C[:, 1], C[:, 0]]; lay(img, paper, q.astype(np.float32), x0=S[:, 0], y0=S[:, 1], x1=S[:, 2], y1=S[:, 3], bend=S[:, 4], col=own * ((.30 + 1.15 * t) * g.uniform(.7, 1.3, len(S)))[:, None] + rgb('ff9a4a') * (hot * t ** 2)[:, None], wide=g.uniform(2, 6, len(S)), press=.12 + .66 * t, soft=.17, alpha=.85, head=.2, tail=.4, streak=.35, cell=2.3)
    w = of('白_幕左'); e = np.where(w, np.clip(GLOW, 0, 1) * np.clip(1.7 / np.maximum(COLD, 1), 0, 1) * ss(-7.9, -4.6, p[..., 0]), 0).astype(np.float32); img = img * (1 + e[..., None] * (rgb('ffd3a0') / rgb('ebe3d2') - 1) * 1.6); S, C = along(D, ids, e ** 1.6, 260, (60, 420), g); t = e[C[:, 1], C[:, 0]]; return lay(img, paper, w.astype(np.float32), x0=S[:, 0], y0=S[:, 1], x1=S[:, 2], y1=S[:, 3], bend=S[:, 4], col=rgb('eebd86') * (.26 + .9 * t)[:, None], wide=g.uniform(3, 9, len(S)), press=.12 + .5 * t, soft=.17, alpha=.7, head=.25, tail=.45, streak=.38, cell=2.5)
def stage(img):
    """台面磨得亮：火星底下是金的，左右映着头顶那几件衣裳的颜色，一道道横着；离得远就没了。两个人的影子朝两边倒。"""
    g = np.random.default_rng(83); f = of('地'); e = np.where(f, np.clip(GLOW * 2.2, 0, 1) * np.exp(-((xx - HIT[0] - 50) / 500) ** 2) * ss(1650, 1750, yy), 0).astype(np.float32); sh = np.where(f, ss(.34, .10, GLOW * (1 + (COLD / 2.6) ** 2)) * np.exp(-((xx - HIT[0]) / 620) ** 2), 0); img = img * (1 - .55 * cv2.GaussianBlur(sh.astype(np.float32), (0, 0), 3))[..., None]
    k = 520; x, y = HIT[0] + 40 + g.normal(0, 1, k) * 300, 1694 + 162 * g.beta(1.5, 1.1, k); l = g.uniform(60, 330, k) * np.interp(y, (1690, 1856), (.5, 1.1)); q = e[y.astype(int), np.clip(x.astype(int), 0, W - 1)]; u = x + g.normal(0, 46, k); pal = np.stack([rgb(c) for c in ('b06a22', 'd98a34', 'e8a848', 'c9582a', '9c1d20', '2a568c')]); i = np.digitize(u, (1390, 1500, 1660, 1740, 1900)); i = np.where(g.random(k) < .22, 2, i); lay(img, paper, f.astype(np.float32), x0=x - l / 2, y0=y, x1=x + l / 2, y1=y + g.normal(0, 1, k), col=pal[i] * (.30 + .95 * q)[:, None], wide=np.interp(y, (1690, 1856), (2.0, 7.5)) * g.uniform(.6, 1.5, k), press=np.clip(.02 + .85 * q, 0, .9), soft=.2, alpha=.88, head=.35, tail=.4, streak=.32, cell=2.4)
    k = 210; y = 1700 + 152 * g.random(k); x = HIT[0] + 6 + g.normal(0, 1, k) * (12 + .34 * (y - 1690)); l = g.uniform(24, 120, k) * np.interp(y, (1690, 1856), (.6, 1.1)); q = np.abs(x - HIT[0] - 6) / 84; return lay(img, paper, f.astype(np.float32), x0=x - l / 2, y0=y, x1=x + l / 2, y1=y, col=np.stack([rgb('fff0c0'), rgb('ffcf74'), rgb('f59a44')])[np.clip(q * 2.4 + g.normal(0, .5, k), 0, 2).astype(int)], wide=np.interp(y, (1690, 1856), (1.6, 5.5)) * g.uniform(.6, 1.4, k), press=np.clip(.90 - .5 * q, .2, 1), soft=.2, alpha=.88, head=.35, tail=.35, streak=.25, cell=2.2)


# ---------- 火星 ----------
def star(img):
    """架住的那一下：一团白金色，几根长短不齐的芒。"""
    g = np.random.default_rng(3); cx, cy = HIT; R = []
    for a, l, w in ((97, 190, 7), (62, 104, 5.5), (34, 176, 7), (4, 84, 4.5), (-22, 140, 6), (-58, 90, 5), (-86, 150, 6.5), (126, 84, 4.5), (158, 62, 4), (-128, 60, 4), (48, 70, 4), (-6, 58, 4), (80, 66, 4)): a = np.radians(a + g.normal(0, 3)); s = np.linspace(0, 1, 12); R.append((np.c_[cx + np.cos(a) * l * s, cy - np.sin(a) * l * s + 5 * g.normal() * s * (1 - s)], w * (1 - s) ** 1.3 + .5))
    a = np.maximum(draw(R), ss(1.15, .75, np.hypot((xx - cx) / 21, (yy - cy) / 26) + .16 * noise(14, 91))); img = img + (rgb('ff9a3c') * .50 * gl(cx, cy, 58, 62)[..., None] + rgb('ffb45a') * .15 * gl(cx, cy, 160, 160)[..., None]); img = over(img, blur(a, 3) * .75, rgb('ffc860') * 1.1); return over(img, a, rgb('fff4d2') * 1.25)
def sparks(img, k, seed, wide=1.0):
    """火星从碰上的那一点飞出去，受着重力往下弯；头亮、尾巴红。"""
    g = np.random.default_rng(seed); u = g.random(k); a = np.radians(np.where(u < .50, g.normal(52, 30, k), np.where(u < .80, g.normal(-46, 24, k), g.normal(118, 18, k)))); v = np.minimum(g.gamma(3.4, 1.7, k) + 1.2, 12.5); t = g.uniform(.05, .20, k); dt = g.uniform(.012, .034, k); bins = {}
    for i in range(k):
        s = np.linspace(max(t[i] - dt[i], 0), t[i], 10); x = v[i] * np.cos(a[i]) * s * reach(a[i:i + 1])[0] ** .5; z = v[i] * np.sin(a[i]) * s - 14 * s * s; X = np.c_[HIT[0] + x * PPM, HIT[1] - z * PPM]; low = X[:, 1] > FEET; X[low, 1] = FEET - (X[low, 1] - FEET) * .45; w = np.linspace(.15, 1, 10) ** 1.4 * g.uniform(1.4, 3.3) * wide; heat = np.clip(t[i] / .20 * .55 + g.normal(.05, .10), 0, .8)
        for j, (a_, b_) in enumerate(((0, 4), (3, 8), (7, 10))): bins.setdefault(int(np.clip(heat + .34 - .17 * j, 0, .999) * 6), []).append((X[a_:b_], w[a_:b_]))
    for b in sorted(bins, reverse=True): m = draw(bins[b]); c = ramp((b + .5) / 6); img = over(img, m, c * 1.25) + (.30 * blur(m, 6))[..., None] * c
    return img


# ---------- 两个人 ----------
tooth = cv2.resize(paper[BY:BY + h2 // 2, BX:BX + w2 // 2], (w2, h2), interpolation=cv2.INTER_LINEAR); even = np.full((h2, w2), .5, np.float32); warm_ = B['火'] / (1 + (np.linalg.norm(B['在'] - CLASH, axis=-1) / .46) ** 2) * B['有']
def shade(x, y, z): return np.clip(B['朝'] @ (np.float32([x, y, z]) / np.linalg.norm([x, y, z])).astype(np.float32), 0, 1)
def ways():          # 她身上每个点，衣褶、头发丝在画面上朝哪边
    a = shade(-.3, -.5, .8) * .6 + B['深浅'] * .5; return edge(np.where(she, a, 0).astype(np.float32), 1.6, 5)
def hers(a, m, v, k, long, wide, g, W2, top=1.0, col=None, on=None, press=(.25, .6), alpha=.85, soft=.17):
    """在她身上一小块里顺着走一批笔触。"""
    v = np.where(m, np.clip(v, 0, 1), 0).astype(np.float32); S, C = along2(W2, np.where(m, 1, 0).astype(np.int32), v, k, long, g)
    if not len(S): return a
    q = v[C[:, 1], C[:, 0]]; c = CREAM * (top * q)[:, None] if col is None else col * (top * q)[:, None]; return lay(a, tooth if on is None else on, m.astype(np.float32), x0=S[:, 0], y0=S[:, 1], x1=S[:, 2], y1=S[:, 3], bend=S[:, 4], col=c, wide=g.uniform(*wide, len(S)), press=press[0] + press[1] * q, soft=soft, alpha=alpha, head=.2, tail=.4, streak=.3, cell=2.4)
def along2(D2, one, w, k, long, g):          # 和 along 一样，只是在两倍密的那一小块上
    from hand import _trace
    q = w[::2, ::2].astype(np.float64).ravel(); t = q.sum()
    if t <= 0: return np.zeros((0, 5), np.float32), np.zeros((0, 2), int)
    i = g.choice(q.size, k, p=q / t); y, x = np.minimum((i // w[::2, ::2].shape[1]) * 2 + g.integers(0, 2, k), h2 - 1), np.minimum((i % w[::2, ::2].shape[1]) * 2 + g.integers(0, 2, k), w2 - 1); o = _trace(D2, one, x.astype(np.float32), y.astype(np.float32), g.uniform(*long, k).astype(np.float32), 1.5); m = o[:, 5] > 6; return o[m, :5], np.c_[x, y][m]
def look():
    """脸上就几笔：低着的眼睛，眉，嘴角往上带一点。她每回见你都是笑着的。"""
    E = [([(1240, 305), (1247, 301), (1256, 302)], 1.0), ([(1241, 313), (1247, 315.5), (1254, 313)], 1.6), ([(1243, 337.5), (1249, 337), (1255, 333.5)], 1.3), ([(1236, 325), (1240, 326.5)], .9)]; return cv2.GaussianBlur(draw([(bend(q), np.full(len(bend(q)), r)) for q, r in E], w2, h2), (0, 0), .5)
def tailor(a):
    """裁缝：比人淡一档的墨。黑衣裳、黑袜子是一整块，边上洇开一点；银头发、白里子、脸和两片刃是粉笔擦出来的。"""
    g = np.random.default_rng(89); W2 = ways(); t = B['深浅']; up = shade(-.25, -.45, .86); face_ = np.zeros((h2, w2), np.uint8); cv2.fillPoly(face_, [np.int32([(1231, 318), (1238, 306), (1249, 303), (1266, 306), (1282, 322), (1309, 334), (1304, 352), (1276, 364), (1250, 363), (1243, 345), (1245, 333)])], 1); outside = cv2.distanceTransform((~she).astype(np.uint8), cv2.DIST_L2, 5); inside = cv2.distanceTransform(she.astype(np.uint8), cv2.DIST_L2, 5)
    hair = lambda l, k, c: _lic(noise(c, k, h=h2, w=w2), edge(cv2.GaussianBlur(she.astype(np.float32), (0, 0), 14), 3, 9), l) * .8; a = over(a, np.clip(np.exp(-outside / 8) * (.24 + .52 * np.clip(hair(50, 42, 3.4), -.4, 1)), 0, 1) * ~she, rgb('1d1b1b')); a = over(a, cv2.GaussianBlur(she.astype(np.float32), (0, 0), .8), rgb('131112'))
    skin = is_('她_身', '她_手') & (t > .50); head = is_('她_头'); face = head & (face_ > 0); locks = (head & ~face) | is_('她_发'); inner = is_('她_摆') & (t > .46); coat = is_('她_摆', '她_身', '她_手') & ~inner & ~skin; leg = is_('她_腿'); fold = np.clip(up * 1.25 - .2, 0, 1)
    ridge = ss(.52, .95, fold) * (.4 + 1.6 * t); a = hers(a, coat, ridge, 230, (60, 260), (1.6, 5), g, W2, .10, on=even, press=(.35, .4), alpha=.7, soft=.35); a = hers(a, coat, ridge ** 2, 60, (60, 240), (1.4, 3.4), g, W2, .20, press=(.30, .45)); a = hers(a, leg, shade(-.75, -.30, .55) ** 4, 70, (60, 260), (1.6, 4.5), g, W2, .10, on=even, press=(.35, .4), alpha=.7, soft=.35)
    v = np.where(inner, .16 + .66 * fold ** 1.1, 0); a = over(a, inner * ss(1.0, 3.5, inside), CREAM * (.62 * v)[..., None] + INK); a = hers(a, inner, v, 420, (30, 260), (2.5, 9), g, W2, .74, press=(.25, .7)); a = hers(a, inner, np.where(inner, ss(.45, .15, up), 0), 90, (40, 220), (2, 6), g, W2, 1.0, INK, on=even, press=(.6, .2), alpha=.8, soft=.3)
    v = np.where(locks, np.clip(np.where(head, .46, .10) + np.where(head, .62, .95) * shade(-.2, -.5, .75) ** 1.6 * t, 0, 1), 0); a = over(a, locks * ss(.5, 2.5, inside), CREAM * (.40 * v)[..., None] + INK); a = hers(a, locks, v ** 1.3, 420, (16, 120), (1.4, 4.0), g, W2, .86, press=(.42, .6)); tail_ = is_('她_发'); a = hers(a, tail_, ss(.62, .25, v), 110, (24, 130), (1.0, 2.8), g, W2, 1.0, INK, on=even, press=(.7, .2), alpha=.85, soft=.3); a = hers(a, locks & ~tail_, ss(.75, .30, v) * .9 + .1, 34, (30, 120), (.9, 1.8), g, W2, 1.0, INK, on=even, press=(.7, .2), alpha=.75, soft=.3)
    s = np.clip(.46 + .60 * shade(-.75, -.45, .45), 0, 1); a = over(a, (face | skin) * ss(.3, 1.8, inside), CREAM * (np.where(face, .84, .62) * s)[..., None]); a = over(a, look(), INK)
    for q in (is_('她_前刃') & ~is_('柄'), is_('她_后刃') & ~is_('柄')): a = over(a, q * np.float32(1), CREAM * (.10 + .62 * ss(.35, .95, shade(-.1, -.45, .9)))[..., None])
    grip = is_('柄'); a = over(a, grip * np.float32(1), INK * .9); a = hers(a, grip, shade(-.2, -.4, .9) ** 4, 260, (8, 46), (1.2, 3.0), g, W2, .52, press=(.3, .6))
    line = border(np.where(she, np.where(inner, 1, np.where(locks, 2, np.where(face | skin, 3, np.where(is_('刃'), 4, 5)))), 0)); a = over(a, cv2.GaussianBlur((line & she).astype(np.float32), (0, 0), .9) * .95, INK)          # 浅的地方外头都勾一道墨，不然化在雾里
    q = warm_ * she; f = np.clip(q * 2.6, 0, 1); own = np.where(inner[..., None], rgb('ffcf8a'), np.where((locks | face | skin)[..., None], rgb('ffd9a4'), np.where(coat[..., None], rgb('3a5aa0'), rgb('c9702e')))); a = over(a, ss(.05, .30, f) * .80, own * (.18 + 1.0 * f)[..., None]); return over(a, ss(.30, .85, f) * .9, ramp(np.clip(1.05 - .9 * f, .1, 1)) * .95)
def hero(a):
    """人：全画面最黑、边最利的一块；只有朝着火星的那几面沾上一点暖。"""
    a = over(a, cv2.GaussianBlur(man.astype(np.float32), (0, 0), .7), rgb('070607')); t = warm_ * man * ~is_('blade', 'guard', 'hilt'); inside = cv2.distanceTransform(man.astype(np.uint8), cv2.DIST_L2, 5); t = t * (.62 + .38 * ss(16, 5, inside)); a = over(a, ss(.12, .26, t) * .92, ramp(np.clip(1.04 - 1.4 * t, .12, 1)) * .85); u = np.clip(np.abs(HIT[1] - (BY + np.arange(h2)[:, None] / 2)) / 200, 0, 1); return over(a, is_('blade_edge') * (.95 - .55 * u).astype(np.float32), rgb('ffe9bc') * (1 - .45 * u)[..., None])
def feet(img):
    """脚底下一点实在的黑，朝看的人这边淡开。"""
    for x, a in ((1502, 26), (1566, 26), (2016, 34)): r = np.hypot((xx - x) / (a * 1.25), (yy - 1815) / 4.5) + .34 * noise(22, int(x), 2, stretch=4.0); img = over(img, ss(1.25, .45, r) * .85, INK * .8); img = over(img, .5 * np.exp(-((xx - x - 4 * noise(9, 7)) / a) ** 2) * ss(1814, 1820, yy) * ss(1856, 1836, yy), INK)
    return img
def blood(img):          # 左上角三滴血，照游戏里现在的样子和位置
    for i in range(3): c = np.float32([2 * (48 + 39 * i), 128]); k = np.linspace(-.55, np.pi + .55, 19); P = np.r_[[c + [0, -54.6]], c + 26 * np.c_[np.cos(k), np.sin(k)]]; m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); img = over(img, m / 255 * (.66 + .22 * (paper < .72)).astype(np.float32), rgb('dcdcd4'))
    return img
def parry(img):
    """架住：火星炸开，照到哪儿哪儿有颜色。"""
    img = img + rgb('ff9a50') * (.030 * gl(*HIT, 460, 380) * (hit & ~of('木_台', '木_桌')))[..., None]; img = stage(dyed(mist(img))); say('颜色'); img = feet(img); img = sparks(star(img), 96, 5); say('火星'); img = back(img, tailor(two(img))); say('裁缝'); img = back(img, hero(two(img))); return sparks(img, 16, 6, .8)


if __name__ == '__main__': save(blood(parry(np.load(f'{layers.OUT}/静色.npy').astype(np.float32))), '架住')
