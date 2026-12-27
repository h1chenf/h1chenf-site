"""把开局小镇那一屏画出来：黑纸上的炭笔，偏冷。整条街都睡着，只有桥头一盏灯笼还亮，灯照到哪儿，哪儿才有颜色。
用法：paint.py      出 FIGHT_WORK/画/小镇.png。先跑 layers.py、sky.py"""
from sky import *
A = dict(np.load(f'{layers.OUT}/镇.npz', allow_pickle=False)); hit, kind, ids, n, p, tone, names = (A[k] for k in ('有', '样', '块', '朝', '在', '深浅', '名')); names = [str(q) for q in names]; ids = np.where(hit, ids + 1, 0)
of = lambda *k: hit & np.isin(kind, [i for i, q in enumerate(names) if any(q.startswith(j) for j in k)])
lit = lambda x, y, z: np.clip(n @ (np.float32([x, y, z]) / np.linalg.norm([x, y, z])).astype(np.float32), 0, 1)
_l = np.load(f'{layers.OUT}/光.npz'); LIGHT = lift(np.stack([_l['天'], _l['灯']], -1).astype(np.float32), ids); AIR, LAMP = LIGHT[..., 0], LIGHT[..., 1]
def flow():          # 每样东西的长轴在画面上朝哪边
    q = np.where(hit[..., None], p, [0, 50, 10]).astype(np.float64); d = (cam.view(q + A['顺'] * 1e-3)[..., :2] - cam.view(q)[..., :2]).astype(np.float32); d[~hit] = (1, 0); return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
def edge(a, fine=2, wide=5):
    """一张灰图上的棱在每个像素朝哪边走。返回 (横, 竖)，长度 1。"""
    b = cv2.GaussianBlur(a, (0, 0), fine); x, y = cv2.Sobel(b, cv2.CV_32F, 1, 0), cv2.Sobel(b, cv2.CV_32F, 0, 1); q = lambda v: blur(v, wide); t = .5 * np.arctan2(2 * q(x * y), q(x * x) - q(y * y)) + np.pi / 2; return np.stack([np.cos(t), np.sin(t)], -1).astype(np.float32)
UP = np.broadcast_to(np.float32([0, 1]), (H, W, 2)).copy(); D = keep('顺', flow); say('取好了'); ONE_ = np.where(hit, 1, 0).astype(ids.dtype); col = lambda *q: np.interp(xx[0], *q).astype(np.float32)[None]; row = lambda *q: np.interp(yy[:, 0], *q).astype(np.float32)[:, None]
ROOF = 985; TILE = of('tile', 'moss') & (yy < 1010); roof = hit & (yy < ROOF) & ~of('plaster', 'plank', 'dark_in', 'glow') & ~((xx > 2640) & (yy > 560)) | TILE; tile, moss, front = TILE, of('moss'), of('wood_罩', 'wood_old_罩')


def rub(w, who, v, k, g, long, wide, top, low=.02, on=paper, dirs=None, one=None, soft=.26, press=(.22, .56), al=.85):
    """顺着东西的走向一笔一笔擦。v：每个像素多想要一笔（0 到 1），越想要越亮。"""
    v = np.where(who, np.clip(v, 0, 1), 0).astype(np.float32); S, C = along(D if dirs is None else dirs, ids if one is None else one, v, k, long, g, 6.0)
    if not len(S): return w
    q = v[C[:, 1], C[:, 0]]; return chalk(w, S, v=low + (top - low) * q * g.uniform(.55, 1.25, len(S)), mask=who, on=on, wide=g.uniform(*wide, len(S)) * (.7 + .5 * q), press=press[0] + press[1] * q, soft=soft, alpha=al, head=.25, tail=.4, streak=.40, cell=2.6)


# ---------- 一、屋顶：一整块黑，只有朝天的瓦背上蹭着一点冷光 ----------
FAR = lambda: col((0, 420, 1100, 1500, 2100, 2600, 3100, 3840), (.40, .66, 1.0, .92, .62, .74, .50, .22))          # 塔那边亮，两头沉下去
def roofs(w):
    g = np.random.default_rng(51); r = per(ids, 5, 3); deep = row((0, 300, 470, 640, 800, 930, 985), (1.0, 1.0, .84, .42, .26, .34, .42)); patch = ss(-.55, .75, noise(210, 58, 2) + .25); crown = lit(-.45, .10, .88); v = np.clip(AIR * 2.1 - .16, 0, 1) ** 1.3 * FAR() * deep * (.25 + .75 * patch) * np.where(moss, .15, 1); v = np.where(tile, v * (.55 + .45 * r[..., 0]) * np.where(r[..., 1] < .10, .10, 1), 0).astype(np.float32)          # 有的瓦没了，是个黑洞
    form = .5 + .9 * crown ** 1.5 * np.clip(AIR * 4, .25, 1); w = np.where(tile, .0062 * form + .072 * v * (.35 + .65 * crown), w); top = tile & ~moss
    w = rub(w, top, v * crown ** 2, 1500, g, (50, 300), (4.5, 9.5), .20, .016, on=smooth, one=ONE_, soft=.42, press=(.35, .35), al=.55); w = rub(w, top, v * crown ** 3, 900, g, (40, 220), (3.0, 7.0), .38, .026, one=ONE_, press=(.24, .52)); seam = top & (crown < .45); return rub(w, seam, np.clip(v * 2, 0, 1), 700, g, (50, 260), (1.6, 3.6), .005, .005, on=smooth, one=ONE_, soft=.4, press=(.6, .3), al=.8)          # 瓦垄和瓦垄中间压一道黑
def broken(back):
    """屋脊上那一排瓦牙：多少年没人修，一段一段地掉了。返回掉了的那几片（露出后头的天）。"""
    g = np.random.default_rng(62); sky_ = np.zeros((H, W), bool); sky_[16:] = ~hit[:-16]; m = hit & (yy < 620) & ~of('thread', 'wax', 'brass', 'moss'); k, c = np.unique(ids[m], return_counts=True); s = np.bincount(np.searchsorted(k, ids[m]), sky_[m], len(k)); cx, cy = np.bincount(np.searchsorted(k, ids[m]), xx[m], len(k)) / c, np.bincount(np.searchsorted(k, ids[m]), yy[m], len(k)) / c; small = (c < 1300) & (s / c > .30); lost = np.zeros(len(k), bool)
    for x, y, r in ((560, 540, 60), (250, 540, 34), (930, 410, 46), (1172, 410, 26), (1640, 236, 26), (1880, 236, 40), (2300, 416, 60), (2560, 236, 40), (2790, 236, 95), (3130, 236, 30), (3400, 236, 60)): lost |= small & (np.hypot((cx - x) / 1.0, (cy - y) / 1.6) < r)
    hook = of('wood') & (np.abs(yy - 558) < 26) & (((np.abs(xx - 3681) < 20) & (p[..., 1] < 1.2)) | (np.abs(xx - 3696) < 14)); return np.isin(ids, k[lost & (g.random(len(k)) < .88)]) & hit | hook          # 右边檐角上挂铃的空钩子也不要
def ridges(w):
    """屋脊、翘角：贴着天的那一道边，断断续续。细的线、塔刹只留黑。几层檐口上各有一道冷光，把一层层分开。"""
    g = np.random.default_rng(52); who = roof & ~tile & ~of('thread', 'wax', 'brass'); w = np.where(who, .0052 + .020 * np.clip(AIR * 2 - .2, 0, 1) * FAR(), w); w = np.where(of('thread', 'wax', 'brass') & (yy < ROOF), .0050 + .008 * AIR, w); up = np.zeros((H, W), bool); up[7:] = ~hit[:-7]; e = blur((up & who).astype(np.float32), 1.8); w = rub(w, who, np.clip(e * 1.5, 0, 1) * FAR() * (.35 + AIR), 240, g, (40, 240), (1.6, 3.2), .22, .03, dirs=keep('脊', lambda: edge(hit.astype(np.float32), 1.6, 5)), one=ONE_, soft=.34, press=(.35, .5)); big = np.bincount(ids.ravel()); board = of('wood_前', 'wood_old_前') & (yy > 380) & (yy < 1000) & (big[ids] > 5000) & (np.abs(D[..., 1]) < .22); board &= cv2.morphologyEx(board.astype(np.uint8), cv2.MORPH_OPEN, np.ones((25, 25), np.uint8)) == 0; return rub(w, board, np.clip(AIR * 3.0 - .35, 0, 1) * lit(0, -.35, .93) ** 2 * FAR() * ss(-.4, .5, noise(170, 63)), 240, g, (90, 420), (1.8, 3.6), .11, .012, on=smooth, soft=.45, press=(.30, .40), al=.7)
def grass(w):
    """屋脊上、檐口上长出来的草。"""
    g = np.random.default_rng(64); L, P_ = [], []
    for x, y, k, h in ((430, 536, 9, 46), (640, 536, 5, 34), (880, 408, 8, 40), (1216, 408, 11, 62), (1560, 226, 6, 38), (1700, 226, 4, 26), (1968, 228, 7, 44), (2210, 414, 8, 46), (2560, 232, 5, 34), (2820, 232, 12, 66), (3080, 232, 5, 32), (3452, 232, 9, 50), (1010, 950, 6, 34), (2250, 950, 5, 30)):
        for i in range(k): b = x + g.normal(0, 13); t = h * g.uniform(.45, 1.15); d = g.normal(5, 11); s = np.linspace(0, 1, 9); L.append((np.c_[b + d * s ** 2, y + 6 - t * s], 2.6 * (1 - s) ** .7 + .7))
    return w + (.0045 - w) * draw(L)


# ---------- 二、廊子、亭子、铺子：背着光，全是黑的，离得远的化进雾里 ----------
def timber(w, back):
    """柱、梁、栏杆、人、家什。廊子外头是雾，越往里的东西越让雾吃掉；铺子里头没有雾，是一团黑。"""
    g = np.random.default_rng(53); who = hit & ~roof & (yy < 1565) & ~of('deck', 'path', 'puddle'); open_ = np.interp(xx[0], (0, 900, 1000, 2560, 2660, 3400, 3500, 3840), (.70, .84, 1, 1, .10, .10, .5, .4))[None]; haze = np.clip(1 - np.exp(-np.clip(p[..., 1] - .1, 0, None) * .16), 0, .62) * open_ * ss(960, 1030, yy); haze = haze * np.where(of('npc', 'hemp', 'skin', 'indigo', 'white', 'straw', 'paper') & (xx > 1400) & (xx < 1700), .80, 1); air = np.clip(AIR * 2.0 - .06, 0, 1)
    haze = haze * np.where(of('stone', 'path') & (xx < 1000), .55, 1); w = np.where(who, ((.0066 + .036 * air ** 1.2) * (1 - haze) + back * haze) * (1 + np.where(of('npc', 'hemp', 'skin', 'indigo', 'white', 'straw', 'plaster', 'plank'), .04, .11) * keep('顺笔', lambda: strokes(D, 40, 22, 3.4))), w); side = np.clip(np.abs(n[..., 0]) * 1.4 - .4, 0, 1); near = col((0, 700, 1000, 1500, 1960, 2400, 2560, 2700, 3840), (.14, .30, .75, 1.0, 1.0, .9, .6, .10, .10)); w = rub(w, who, np.where(front, side, side * .5) * near * ss(1000, 1090, yy) * ss(1560, 1500, yy) + air ** 1.4 * .7 * near, 380, g, (60, 380), (1.6, 4.2), .17, .03, soft=.36, press=(.30, .45))
    # 铺子里头：一面灰墙，磨刀的人是墙前头弯着的一个黑影；主角走过去也看得清
    pegs = of('wood_old') & (xx > 2920) & (xx < 3030) & (yy > 1115) & (yy < 1245) & (p[..., 1] < 2.6); inside = who & (p[..., 1] > 2.9) & (xx > 2640) & (xx < 3460) & (yy < 1432) | pegs
    dim = .072 * ss(1010, 1200, yy) * ss(1500, 1380, yy) * col((2640, 2760, 3000, 3300, 3460), (.75, 1.0, .95, .62, .40)); w = np.where(inside, dim * (.86 + .06 * keep('顺笔', lambda: strokes(D, 40, 22, 3.4)) * ~pegs) + .006, w)
    k = 260; x, y = g.uniform(2620, 3460, k), g.uniform(1050, 1430, k); w = chalk(w, mid(x, y, g.uniform(90, 420, k), np.radians(g.normal(0, 3, k))), v=dim[y.astype(int), x.astype(int)] * g.uniform(.7, 1.35, k), mask=inside, on=smooth, wide=g.uniform(5, 26, k), press=.55, soft=.5, alpha=.5, head=.4, tail=.45, streak=.4, cell=5.0)
    w = w + (.009 - w) * draw([([(3050, 1178), (3074, 1160), (3094, 1140)], 13)]); t = np.radians(np.linspace(178, 262, 40)); wheel = np.c_[3175 + 95 * np.cos(t), 1341 + 93 * np.sin(t)]          # 脖子补上；背上、磨盘上朝灯那边断断续续蹭几下
    for P, wd in ((wheel, 5), ([(2978, 1256), (2991, 1222), (3016, 1186), (3046, 1161)], 6)): S, U = cut(P, 34, 9, g, .9); w = chalk(w, S, v=.032 * g.uniform(.5, 1.2, len(S)), wide=wd * g.uniform(.7, 1.3, len(S)), press=g.uniform(.35, .65, len(S)), soft=.3, alpha=.8, head=.25, tail=.35, streak=.4, cell=2.4)
    return w


def lanterns(w, back):
    """白纸灯笼：没点着，纸让后头的雾透得发灰，骨子是黑的。左数第四盏纸破了，看得见后头。"""
    g = np.random.default_rng(54); who = of('paper', 'glow_罩', 'glow_前'); m = who & (yy > ROOF) & (yy < 1330) & ~(of('glow_前') & (yy > 1230)); f = col((0, 900, 1000, 2600, 2700, 3840), (.22, .34, 1.0, 1.0, .10, .20)); u = np.abs(n[..., 0]); w = np.where(who & (yy < ROOF), .006, w); w = np.where(m, (.062 + .080 * (1 - u) + .035 * np.clip(AIR * 2, 0, 1)) * f, w); one = ids * m; w = rub(w, m, np.where(m, .4 + .6 * (1 - u), 0) * (f > .3), 300, g, (14, 60), (3, 7), .165, .06, on=smooth, dirs=UP, one=one.astype(ids.dtype), soft=.42, press=(.35, .30), al=.55); e = border(np.where(m, (n[..., 0] * 40).astype(int), 0)); w = np.where(m & e, w * .58, w)
    x, y = cam.view([18.475, -1.6, 3.55])[:2]; a = np.linspace(0, 2 * np.pi, 15)[:-1]; r = g.uniform(.55, 1.15, 14); T = np.zeros((H, W), np.uint8); cv2.fillPoly(T, [np.int32(np.c_[x + 5 + 19 * r * np.cos(a), y + 6 + 24 * r * np.sin(a)] * 16)], 255, cv2.LINE_AA, 4); T = T / np.float32(255) * m; w = w + (back * .92 - w) * T; return w + (.012 - w) * draw([([(x + q, y - 40), (x + q * 1.35, y + 4), (x + q, y + 44)], 1.5) for q in (-6, 13)]) * m


# ---------- 三、地 ----------
def ground(w, back):
    """湿地：映着廊子外头那片雾，横着一笔一笔；桥板一条条；前沿一道亮边，脚能踩到哪儿就到哪儿。"""
    g = np.random.default_rng(55); deck, path = of('deck'), of('path', 'puddle'); fog = gl(1960, 1440, 720, 130); lay_ = lambda w, m, k, x, y, l, v, wide, pr, on=paper, sf=.26, al=.72: chalk(w, np.c_[x - l / 2, y, x + l / 2, y + g.normal(0, .8, k)], v=v, mask=m, on=on, wide=wide, press=pr, soft=sf, alpha=al, head=.4, tail=.45, streak=.38, cell=2.6)
    w = np.where(path, .012 + .024 * AIR + .024 * gl(1000, 1500, 640, 110) + .012 * gl(2900, 1500, 700, 110), w); w = np.where(deck, .010 + .125 * fog * np.clip(AIR * 7, 0, 1) ** .6, w)
    out = (path | of('stone_dark') & (yy < 1465)) & (p[..., 1] > 2.0); melt = np.where((xx > 928) & (xx < 2600), .99, .78); w = np.where(out, w + (back * (.80 + .20 * (melt > .9)) - w) * melt, w); path = path & (p[..., 1] < 2.0)          # 栏杆外头那两截岸泡在雾里，看不见
    k = 420; x, y = 1960 + g.normal(0, 480, k), 1462 + 112 * g.beta(1.0, 1.7, k); w = lay_(w, deck, k, x, y, g.uniform(60, 420, k), .24 * np.exp(-((x - 1960) / 600) ** 2) * ss(1580, 1465, y) * g.uniform(.6, 1.4, k), g.uniform(1.6, 5, k), g.uniform(.25, .7, k))
    k = 260; x, y = np.where(g.random(k) < .58, g.normal(620, 330, k), g.normal(3050, 420, k)), 1500 + 280 * g.beta(1.0, 1.4, k); l = g.uniform(90, 560, k); w = lay_(w, path, k, x, y, l, np.interp(np.abs(x - np.where(x < 1900, 700, 2900)), (0, 700), (.090, .034)) * np.interp(y, (1500, 1780), (1.2, .62)) * g.uniform(.6, 1.5, k), np.interp(y, (1490, 1790), (1.6, 6)) * g.uniform(.6, 1.5, k), g.uniform(.25, .65, k))
    for m, x0, x1, y0, v in ((path, 0, 690, 1791, .19), (path, 2596, W, 1791, .16), (deck, 966, 2440, 1574, .42)): S, U = cut(np.c_[np.linspace(x0, x1, 30), np.full(30, float(y0))], 260, 12, g, .8); c = (S[:, 0] + S[:, 2]) / 2; w = chalk(w, S, v=v * np.interp(np.abs(c - 1900), (0, 900, 1900), (1.0, .7, .25)) * g.uniform(.7, 1.2, len(S)), wide=g.uniform(3.0, 5.4, len(S)), press=g.uniform(.5, .85, len(S)), soft=.2, alpha=.9, head=.08, tail=.14, streak=.3, cell=2.4)          # 前沿的亮边
    return w
def banks(w):
    """桥底下和两边的石坎：黑的，只在上沿蹭几下。"""
    g = np.random.default_rng(56); who = hit & (yy > 1565) & ~of('deck', 'path', 'puddle'); air = np.clip(AIR * 1.6 - .1, 0, 1); f = row((1560, 1850, 2160), (1, .5, .12)); _, part, size, _ = cv2.connectedComponentsWithStats((~hit & (yy > 1600)).astype(np.uint8), connectivity=4); gap = (size[:, 4] < 2500)[part] & (part > 0); w = np.where(who | gap, .0056 + .014 * air * f, w); return rub(w, who, np.clip(AIR * 2.2 - .15, 0, 1) * f, 170, g, (60, 320), (2.0, 6.0), .11, .012)


# ---------- 四、一盏灯 ----------
LAMP_AT = cam.view(layers.LAMP)[:2]; OWN = dict(wood='b4702f', wood_old='a8682f', deck='ab7c40', path='a08a64', puddle='a08a64', stone='97906f', stone_dark='7d7866', hemp='dda95a', hemp_pale='d9b880', plaster='c9954e', plank='a0642e', steel='e6dcc4', indigo='2f66a8', indigo_pale='5c86b4', moss='5f7a38', tile='8a7a62', npc_dark='5a4630', skin='c98a58', paper='e6bd7c', iron='6a5a48', straw='b98a40', brass='c08a3a', leather='7a4a28')
def lamplight(img):
    """只有这一小圈有颜色：木头是木头，青苔是青苔，招牌是招牌。出了圈就还是黑纸。"""
    g = np.random.default_rng(57); r = np.linalg.norm(p - layers.LAMP, axis=-1); e = np.where(hit, np.clip(LAMP * 1.15, 0, 1) / (1 + (r / 1.45) ** 3.0), 0).astype(np.float32); own = np.zeros((H, W, 3), np.float32); hand_ = keep('顺笔', lambda: strokes(D, 40, 22, 3.4))
    for i, q in enumerate(names):
        k = q.rsplit('_', 1)[0]
        if k in OWN: own[hit & (kind == i)] = rgb(OWN[k])
    has = own.any(-1) & ~((xx > 2920) & (xx < 3030) & (yy > 1115) & (yy < 1245)); e = np.where(has, e, 0); v = np.clip(e * 1.15, 0, 1); a = np.clip(v * 2.6, 0, 1)[..., None]; img = img * (1 - .72 * a) + own * (.62 * v ** 1.1 * (1 + .16 * hand_))[..., None] * a ** .5
    for k, wd, on, ps, al in ((900, (5, 15), smooth, .6, .45), (1100, (2.0, 6.0), paper, .66, .85)):
        S, C = along(D, ids, v ** 1.15, k, (30, 240), g); q = v[C[:, 1], C[:, 0]]; c = own[C[:, 1], C[:, 0]] * (.98 * np.clip(q * g.uniform(.6, 1.35, len(q)), 0, 1.05))[:, None]; lay(img, on, None, x0=S[:, 0], y0=S[:, 1], x1=S[:, 2], y1=S[:, 3], bend=S[:, 4], col=c, wide=g.uniform(*wd, len(S)), press=ps * np.clip(.30 + q, 0, 1.1), soft=.32 if on is smooth else .24, alpha=al * np.clip(q * 3, 0, 1), head=.25, tail=.4, streak=.40, cell=2.8)
    x, y = LAMP_AT; f = of('deck', 'path'); k = 84; X, Y = x + 30 + g.normal(0, 1, k) * 84, 1484 + 290 * g.beta(1.2, 1.3, k); l = g.uniform(40, 200, k) * np.interp(Y, (1480, 1780), (.6, 1.1)); q = np.exp(-(np.abs(X - x - 30) / 130) ** 1.6); lay(img, smooth, f.astype(np.float32), x0=X - l / 2, y0=Y, x1=X + l / 2, y1=Y + g.normal(0, .8, k), col=rgb('bd7d3e') * (.05 + .25 * q * g.uniform(.4, 1.3, k))[:, None], wide=np.interp(Y, (1480, 1780), (2.0, 7.0)) * g.uniform(.6, 1.4, k), press=np.clip(.25 + .5 * q, 0, .8), soft=.42, alpha=.62, head=.4, tail=.45, streak=.46, cell=2.6)          # 湿地上拖着的一道
    k = 90; s = np.r_[np.c_[2442 - 70 * g.random(k // 2) ** 1.6, 1561 + g.normal(0, 4, k // 2)], np.c_[2604 + g.normal(0, 13, k - k // 2), 1550 - 84 * g.random(k - k // 2) ** 2]]; t = g.uniform(-1.0, 1.0, k); l = g.uniform(2, 6, k); lay(img, paper, hit.astype(np.float32), x0=s[:, 0] - l * np.cos(t), y0=s[:, 1] - l * np.sin(t), x1=s[:, 0] + l * np.cos(t), y1=s[:, 1] + l * np.sin(t), col=rgb('74883c') * g.uniform(.05, .22, k)[:, None], wide=g.uniform(3, 7, k), press=g.uniform(.4, .8, k), soft=.30, alpha=.75, head=.4, tail=.5, streak=.5, cell=2.2)          # 桥角上、柱脚上的青苔，灯照着才看得出是绿的
    shell = of('glow_罩') & (xx > 2300); s = np.clip(-n[..., 1], 0, 1); img = np.where(shell[..., None], rgb('ffc06a') * (.34 + .72 * s ** 1.5 * np.exp(-((yy - y - 6) / 44) ** 2))[..., None], img); return img + rgb('ff9a3c') * (.012 * gl(x, y, 90, 90))[..., None]
def fire_below(img):
    """水里照着的塔火：一小点，横着断成几截。画面里除了灯，只有它有颜色。"""
    g = np.random.default_rng(58); y0 = 2 * HORIZON - FIRE[1]; k = 34; y = y0 + g.normal(0, 26, k); x = FIRE[0] + g.normal(0, 3.5, k) + 5 * np.sin(y / 9); q = np.exp(-((y - y0) / 30) ** 2); l = 8 + 26 * q * g.uniform(.5, 1.2, k); free = (~hit).astype(np.float32); return lay(img, smooth, free, x0=x - l / 2, y0=y, x1=x + l / 2, y1=y + g.normal(0, .4, k), col=np.where(q[:, None] > .62, rgb('ffd58a'), rgb('f08a34')) * (.35 + .85 * q)[:, None], wide=g.uniform(1.6, 3.4, k), press=.8, soft=.35, alpha=.9, head=.35, tail=.35, streak=.2, cell=2.4)


# ---------- 五、人 ----------
def body():
    """主角站在桥上的样子，从新工程里取出来的（dump.gd）。返回 (整个人, 刀)，0 到 1。"""
    import json
    b, j = open(f'{layers.WORK}/人/站.bin', 'rb').read(), json.load(open(f'{layers.WORK}/人/站.json')); M = np.zeros((2, H, W), np.uint8)
    for q in j['parts']: V = np.frombuffer(b, np.float32, q['verts'] * 3, q['from']).reshape(-1, 3); F = np.frombuffer(b, np.int32, q['tris'] * 3, q['from'] + q['verts'] * 36).reshape(-1, 3); s = cam.view(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1))[:, :2]; [cv2.fillConvexPoly(M[i], np.round(t * 16).astype(np.int32), 255, cv2.LINE_AA, 4) for t in s[F] for i in ((0, 1) if 'blade' in q['mat'] else (0,))]
    return M[0] / np.float32(255), M[1] / np.float32(255)
def hero(img):
    """人：全画面最黑、边最利的一块。刀口上一道冷光，脸和肩朝着灯的那条边沾一点点暖。"""
    m, b = body(); g = np.random.default_rng(67); low = np.zeros((H, W), np.float32)
    for x, a in ((1902, 26), (1944, 30)): low = np.maximum(low, ss(1.3, .35, np.hypot((xx - x) / (a * 1.3), (yy - 1514) / 5.5) + .30 * noise(18, int(x), 2, stretch=4.0)))
    img = img * (1 - .82 * low * (1 - m))[..., None]; drop = np.flipud(m)[(np.arange(H) + (H - 1 - 2 * 1513)) % H] * ss(1513, 1518, yy) * ss(1574, 1530, yy); img = img * (1 - .46 * blur(drop, 3) * of('deck'))[..., None]          # 脚底下一点实在的黑，湿木板上拖着一截影子
    img = img + (rgb('080809') - img) * m[..., None]; sh = lambda a, dx, dy: np.roll(np.roll(a, dy, 0), dx, 1); e = cv2.GaussianBlur(np.clip(m - sh(m, -5, 1), 0, 1) * (1 - b) * m, (0, 0), 1.0) * ss(1440, 1200, yy) * ss(-.9, .4, noise(26, 91)); img = img + (rgb('c98240') * .22 - img) * (.80 * e)[..., None]; e = cv2.GaussianBlur(np.clip(b - sh(b, -1, 2), 0, 1), (0, 0), .7) * ss(-1.0, .3, noise(60, 92)); return img + (COLD * .40 - img) * (.90 * e)[..., None]
def rain(img):
    """雨很稀，细长的几根，不挡人。水面、地上落开两三圈。"""
    g = np.random.default_rng(66); k = 46; x, y = g.uniform(20, W - 20, k), g.uniform(-150, H - 200, k); l = g.uniform(150, 460, k); a = np.radians(93.2 + g.normal(0, .5, k)); o = ~((np.abs(x - 1960) < 260) & (y + l > 980) & (y < 1560)) & ~((np.abs(x - FIRE[0]) < 90) & (y + l > 1700)); x, y, l, a = x[o], y[o], l[o], a[o]; lay(img, smooth, None, x0=x, y0=y, x1=x + np.cos(a) * l, y1=y + np.sin(a) * l, col=np.tile(COLD * .36, (len(x), 1)), wide=g.uniform(1.0, 1.9, len(x)), press=.75, soft=.4, alpha=g.uniform(.16, .42, len(x)), head=.5, tail=.12, streak=.3, cell=3.0)
    R = [(np.c_[cx + a * np.cos(t := np.linspace(q, q + s, 40)), cy + a * .20 * np.sin(t)], 1.1) for cx, cy, a, q, s in ((336, 1692, 34, .3, 2.6), (336, 1692, 15, 2.6, 3.0), (3392, 1722, 38, 2.9, 2.8), (3392, 1722, 17, .4, 2.6), (2196, 1752, 24, .2, 2.7), (1430, 2076, 24, 3.0, 2.8))]; return img + (COLD * .26 - img) * (.42 * draw(R))[..., None]
def finish(img):
    """老房子没有一条直线：屋顶塌下去一点，柱子歪一点；地面和人脚下不动。纸纹透出来一点。"""
    up = ss(1470, 1000, yy); e = ss(0, 300, np.minimum(np.minimum(yy, H - 1 - yy), np.minimum(xx, W - 1 - xx))); img = cv2.remap(img, xx + e * (up * 7 * noise(620, 81) + 1.6 * noise(210, 82) + .5 * noise(34, 83)), yy + e * (up * 9 * noise(700, 84) + (.25 + .75 * up) * 1.4 * noise(210, 85)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return img * (1 + .10 * (.5 - paper))[..., None]


if __name__ == '__main__':
    back = np.load(f'{layers.OUT}/远.npy').astype(np.float32); gone = broken(back); w = np.where(hit, .003, back).astype(np.float32); w = grass(np.where(gone, back, ridges(roofs(w)))); say('屋顶'); w = lanterns(timber(w, back), back); say('木头'); w = banks(ground(w, back)); w = w * col((0, 520, 3250, 3840), (.72, 1.0, 1.0, .46)) * row((0, 1800, 2160), (1.0, 1.0, .70)); say('地')          # 两边和底下沉回黑纸里
    np.save(f'{layers.OUT}/镇.npy', w.astype(np.float16)); img = finish(fire_below(lamplight(tint(w).astype(np.float32))).astype(np.float32)).astype(np.float32); say('灯'); img = rain(hero(img)); save(img, '小镇')
