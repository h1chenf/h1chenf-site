"""把裁缝戏台画出来：黑纸上的炭笔。没打的时候只有工作台上那盏小油灯给颜色，灯照到哪儿，哪儿才有。
用法：paint.py      出 FIGHT_WORK/画/静.png。先跑 stage.py、layers.py；人站上去打的那一格接着跑 figures.py"""
import cam, layers
from hand import *
A = dict(np.load(f'{layers.OUT}/台.npz', allow_pickle=False)); hit, kind, ids, n, p, uv, names = (A[k] for k in ('有', '样', '块', '朝', '在', '量', '名')); names = [str(q) for q in names]; ids = np.where(hit, ids + 1, 0)
of = lambda *k: hit & np.isin(kind, [i for i, q in enumerate(names) if any(q.startswith(j) for j in k)])
lit = lambda x, y, z: np.clip(n @ (np.float32([x, y, z]) / np.linalg.norm([x, y, z])).astype(np.float32), 0, 1)
_l = np.load(f'{layers.OUT}/光.npz'); LIGHT = lift(np.where(np.isfinite(_l['光']), _l['光'], 0).astype(np.float32), ids); AIR, WIN = LIGHT[..., 0], LIGHT[..., 1]; far = np.where(hit, p[..., 1] + 16, 80).astype(np.float32); say('取好了')
at = lambda *q: cam.view(np.array(q, float))[..., :2]
def flow():          # 每样东西的长轴、每块布的直丝，在画面上朝哪边
    q = np.where(hit[..., None], p, [0, 50, 10]).astype(np.float64); d = (cam.view(q + A['顺'] * 1e-3)[..., :2] - cam.view(q)[..., :2]).astype(np.float32); d[~hit] = (1, 0); return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
D = keep('顺', flow); AIR = np.where(of('白', '黑', '布'), blur(AIR, 1.6), AIR); out = away(border(ids)); g1 = noise(38, 51, 2); hand_ = keep('顺笔', lambda: strokes(D, 40, 22, 3.4))
def edge(a, fine=2, wide=5):
    """一张灰图上的棱在每个像素朝哪边走。返回 (横, 竖)，长度 1。"""
    b = cv2.GaussianBlur(a, (0, 0), fine); x, y = cv2.Sobel(b, cv2.CV_32F, 1, 0), cv2.Sobel(b, cv2.CV_32F, 0, 1); q = lambda v: blur(v, wide); t = .5 * np.arctan2(2 * q(x * y), q(x * x) - q(y * y)) + np.pi / 2; return np.stack([np.cos(t), np.sin(t)], -1).astype(np.float32)
def pic(cx, cy): return 1428.6 + np.asarray(cx, float) * .892857, 514.3 + np.asarray(cy, float) * .892857          # 花窗是照着他那张图放大一块描的，描的时候的坐标 → 画面


# ---------- 一、后厅：雾、大窗、尽头的墙 ----------
def fog():
    """雾：当中往下最亮，人就站在这片亮的前头；往上、往两边退进黑里。大笔横着抹。"""
    g = np.random.default_rng(8); m = .010 + .235 * gl(1920, 1470, 860, 330) + .085 * gl(1920, 1560, 1500, 190) + .070 * gl(1920, 1020, 560, 470) + .018 * gl(1920, 500, 700, 500)
    k = 190; x, y = 1920 + g.normal(0, 520, k), np.sort(g.beta(2.6, 1.15, k)) * 900 + 800; l = g.uniform(360, 1100, k); v = np.interp(np.hypot((x - 1920) / 980, (y - 1480) / 420), (0, .4, 1, 2), (.37, .29, .125, .03)) * g.uniform(.62, 1.28, k); m = chalk(m.astype(np.float32), mid(x, y, l, np.radians(g.normal(0, 7, k))), v=v, on=smooth, bend=g.uniform(-60, 60, k), wide=g.uniform(24, 84, k), press=.55, soft=.55, alpha=.40, head=.4, tail=.45, streak=.42, cell=g.uniform(5, 11, k), seed=3.0); return m
def tracery():
    """大窗和两边的小窗：石头当中挖出一个个洞，洞里才透光。照着他那张图上的样子一个个摆。返回 (透光的地方, 铅条)，0 到 1。"""
    O, L = [], []; add = lambda q: O.append(np.stack(pic(*np.array(q, float).T), 1)); t = np.linspace(0, 1, 16); disk = lambda x, y, r: add([(x + r * np.cos(a), y + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 28)]); line = lambda *q: L.append((np.stack(pic(*np.array(q, float).T), 1), 1.5))
    def light(x0, x1, y1, h, k):          # 一条长窗：直着上去，头上收成一个尖
        c = (x0 + x1) / 2; l = [(x0 + (c - x0) * u ** 1.7, y1 - h * np.sin(u * np.pi / 2)) for u in t]; add([(x0, 1420)] + l + [(x0 + x1 - x, y) for x, y in l[::-1]] + [(x1, 1420)]); [line((x0 + (x1 - x0) * j / k, y1 - h * .55), (x0 + (x1 - x0) * j / k, 1420)) for j in range(1, k)]
    def leaf(x, y, a, l, w): a = np.radians(a); d, e = np.float64([np.cos(a), -np.sin(a)]), np.float64([np.sin(a), np.cos(a)]); r = w * np.sin(np.pi * t ** .62) ; add([(x, y) + d * (u - .4) * l + e * q for u, q in zip(t, r)] + [(x, y) + d * (u - .4) * l - e * q for u, q in zip(t[::-1], r[::-1])])          # 一片叶子一样的小洞：a 朝哪边尖
    def rose(x, y, R, k, turn): [disk(x + R * .56 * np.cos(a), y + R * .56 * np.sin(a), R * .265) for a in np.linspace(0, 2 * np.pi, k + 1)[:-1] + turn]; disk(x, y, R * .17)
    c = 550.5
    for x0, x1, h, k in ((-164, -113, 42, 2), (-98, -10, 66, 3), (10, 98, 66, 3), (113, 164, 42, 2)): light(c + x0, c + x1, 352, h, k)
    rose(c - 105, 252, 41, 6, .52); rose(c + 105, 252, 41, 6, .52); rose(c, 148, 50, 6, 0)
    for q in (-1, 1): [leaf(c + q * x, y, 90 - q * a, l, w) for x, y, a, l, w in ((31, 236, 14, 66, 9), (58, 214, 42, 44, 7), (60, 272, -28, 40, 7), (150, 285, 8, 40, 5), (62, 172, 30, 42, 7), (100, 195, 52, 34, 6), (32, 92, 40, 34, 6))]
    leaf(c, 212, -90, 44, 9)
    for x in (79, 1022): light(x - 34, x - 3, 268, 30, 1); light(x + 3, x + 34, 268, 30, 1); rose(x, 212, 20, 4, .78)
    for y in (428, 547, 668, 788, 918, 1043, 1176): line((c - 166, y), (c + 166, y))
    for y in (370, 480, 592, 705, 820, 930): line((41, y), (117, y)); line((984, y), (1060, y))
    a = np.zeros((H, W), np.uint8); [cv2.fillPoly(a, [(q * 16).astype(np.int32)], 255, cv2.LINE_AA, 4) for q in O]; return a.astype(np.float32) / 255, draw(L)
def hall():
    """后厅。w：每个像素擦了多少粉（0 是黑纸）；m：只有雾。"""
    g = np.random.default_rng(17); m = fog(); air = np.clip(AIR, 0, 1); stone = of('石__尽头', '石__石', '石__脊')
    # 墙：比雾暗一档，抹得平平的；朝着大窗的那一溜棱上，顺着拱擦几笔
    low = ss(1180, 1600, yy); form = .46 + .30 * lit(0, -.4, .9) + .22 * (air - .6); w = np.where(stone, m * (form + (1 - form) * low * .92), m); rim = ss(.10, .60, WIN) * of('石__尽头_石', '石__石', '石__脊') * (1 - low) * ss(-60, 420, yy); w = w + rim * .038; S, C = along(keep('拱', lambda: edge(WIN, 3, 9)), np.where(stone, 1, 0), rim, 420, (90, 520), g); q = rim[C[:, 1], C[:, 0]]; w = chalk(w, S, v=.05 + .13 * q * g.uniform(.6, 1.2, len(S)), on=smooth, mask=stone, wide=g.uniform(1.5, 5, len(S)), press=.62, soft=.30, alpha=.6, head=.25, tail=.4, streak=.5, cell=2.8)
    # 大窗：洞里一格一格的玻璃，深浅都差一点，拿粉笔竖着填；往下化进雾里
    glass, lead = tracery(); pane = of('窗', '铅'); cell = (np.floor((xx - 1775) / 37) + 40 * np.floor((yy - 580) / 107)).astype(np.int64); r = per(np.abs(cell), 3); big = gl(1920, 960, 420, 520); v = (.13 + .30 * big) * (.80 + .36 * r); v = np.where(np.abs(xx - 1920) > 200, v * .60 + .02, v); k = 1500; x, y = np.where(g.random(k) < .74, g.uniform(1775, 2068, k), np.where(g.random(k) < .5, g.uniform(1464, 1534, k), g.uniform(2306, 2376, k))), g.uniform(600, 1500, k); q = v[y.astype(int), x.astype(int)]; v = chalk(v * .82, np.c_[x, y - (l := g.uniform(20, 90, k)), x + g.normal(0, 1, k), y + l], v=q * g.uniform(.85, 1.45, k), wide=g.uniform(4, 13, k), press=g.uniform(.5, .85, k), soft=.34, alpha=.62, head=.3, tail=.4, streak=.35, cell=3.0)
    melt = ss(1600, 1130, yy); dark = m * .30 + .004; full = dark + (v - dark) * glass * (1 - .72 * lead); w = np.where(pane, m * 1.04 + (full - m * 1.04) * melt, w); w = w + .060 * gl(1920, 1000, 300, 560) * (.35 + .65 * (1 - pane * (1 - glass))) + .020 * gl(1920, 900, 640, 640)
    # 窗光斜着下来，散成一把扇子
    k = 13; a = np.radians(np.linspace(-33, 33, k) + g.normal(0, 1.5, k)); x0, y0 = 1920 + 170 * np.sin(a) / np.sin(a[-1]), np.full(k, 1010.0); l = g.uniform(620, 800, k); ray = chalk(np.zeros((H, W), np.float32), np.c_[x0, y0, x0 + np.sin(a) * l, y0 + np.cos(a) * l], v=g.uniform(.4, 1.0, k), on=smooth, wide=g.uniform(18, 60, k), press=.8, soft=.55, alpha=.6, head=.35, tail=.4, streak=.3, cell=8.0); return w + blur(ray, 8) * .075, m


# ---------- 二、幕布、裙子：黑纸上的白粉笔 ----------
def rub(v, soft=.13, tooth=.80): return ss(-soft, soft, v * (1 + tooth) - tooth * paper - .06)          # 横着蹭一层粉：v 多大，纸面就盖住几成
def side(z=.35, y=-.45): return np.where(xx < W / 2, lit(.78, y, z), lit(-.78, y, z))          # 光从台子当中来
def drapes(w, m):
    """黑丝绒：几乎就是纸的黑，只有朝着台心的几道褶子尖上蹭着粉，越往外越没有。后头那几幅泡在雾里。"""
    g = np.random.default_rng(23); air = np.clip(AIR, 0, 1); old = of('黑_旧', '黑_后'); haze = 1 - np.exp(-np.clip(p[..., 1] - 2, 0, None) * .036); s = side(); w = np.where(old, .005 + .040 * s ** 2 * air * (1 - haze) ** .5 + haze * m * .78 * (.80 + .24 * s * air), w)
    front = of('黑_幕', '黑_兜', '布_肩', '黑_侧'); s2 = np.clip(s * 1.3 - .30, 0, 1) ** 1.6 * air ** 2; reach = np.interp(np.abs(xx - W / 2), (600, 900, 1150, 1400, 1700), (1.0, .85, .42, .12, .05)) * np.interp(yy[:, 0], (0, 200, 700, 1500, 1780), (.35, .55, 1.0, .8, .4))[:, None]; w = np.where(front, .0040 + .026 * s2 * reach, w)
    v = np.clip((s2 - .22) / .6, 0, 1) * reach * front * np.where(of('黑_兜', '布_肩'), .55, 1); S, C = along(D, ids, v ** 2.2, 330, (120, 680), g); q = v[C[:, 1], C[:, 0]]; w = chalk(w, S, v=.05 + .17 * q * g.uniform(.6, 1.15, len(S)), mask=front, wide=g.uniform(4, 13, len(S)), press=np.clip(.10 + .50 * q, 0, .66), soft=.13, alpha=.8, head=.25, tail=.45, streak=.42, cell=2.8)
    v = np.clip(s, 0, 1) ** 2 * air * old; S, C = along(D, ids, v, 300, (160, 620), g); q = v[C[:, 1], C[:, 0]]; h = haze[C[:, 1], C[:, 0]]; mm = m[C[:, 1], C[:, 0]]; return chalk(w, S, v=.012 + mm * h * .92 + .05 * q * (1 - h), on=smooth, mask=old, wide=g.uniform(8, 26, len(S)), press=.6, soft=.5, alpha=.30, head=.35, tail=.45, streak=.3, cell=5.0)
def white(w, m, who, v, k, long, wide, g, top=.62, floor=.004, under=.55):
    """一块白布：先抹一层底子，再顺着布的直丝一笔一笔往上加，褶子里头留黑。v：每个像素想要多亮（0 到 1）。"""
    v = np.where(who, np.clip(v, 0, 1), 0).astype(np.float32); w = np.where(who, floor + under * top * v ** 1.25, w).astype(np.float32)
    S, C = along(D, ids, v ** 1.35, k, long, g); q = v[C[:, 1], C[:, 0]]; o = np.argsort(q + g.normal(0, .12, len(q))); S, q = S[o], q[o]; n_ = len(S); w = chalk(w, S, v=top * np.clip(q * 1.06 + g.normal(0, .06, n_), .03, 1), mask=who, wide=g.uniform(*wide, n_) * (.7 + .5 * q), press=np.clip(.22 + .62 * q, 0, .9), soft=.17, alpha=.78, head=.2, tail=.35, streak=.38, cell=2.6)
    d = np.where(who, np.clip(1 - v * 2.6, 0, 1) * ss(.75, .25, AIR), 0); S, C = along(D, ids, d, k // 4, (long[0] * .7, long[1] * .9), g); return chalk(w, S, v=floor + .012, mask=who, on=smooth, wide=g.uniform(wide[0] * .5, wide[1] * .5, len(S)), press=.7, soft=.35, alpha=.7, head=.25, tail=.4, streak=.35, cell=3.0) if len(S) else w
def curtains(w, m):
    g = np.random.default_rng(29); air = np.clip(AIR, 0, 1); s = side(.30, -.50); v = air ** 1.7 * (.10 + 1.0 * np.clip(s * 1.15 - .12, 0, 1) ** 1.2) * np.interp(yy[:, 0], (0, 250, 700, 1300, 1700, 1780), (.35, .55, 1.0, .92, .80, .62))[:, None]; v = v * np.interp(np.abs(xx - W / 2), (500, 1000, 1180, 1420), (1.0, 1.0, .62, .26)); return white(w, m, of('白_幕'), v, 4200, (90, 620), (5, 17), g)
def gowns(w, m):
    """挂着的衣裳。近的五件画足，远的九件泡在雾里，只剩一个淡淡的影子。"""
    g = np.random.default_rng(31); air = np.clip(AIR, 0, 1); s = side(.40, -.45); f = lit(0, -.65, .75)
    def round_(b, z):          # 模特架子：一整块圆的，朝台心那边亮，不去管胸口腰上那些小起伏
        k = b[z]; x = np.arange(k.shape[1], dtype=np.float32); l = np.where(k.any(1), k.argmax(1), 0)[:, None]; r = np.where(k.any(1), k.shape[1] - k[:, ::-1].argmax(1), 1)[:, None]; u = np.clip((x[None] - cv2.blur(l.astype(np.float32), (1, 25))) / np.maximum(cv2.blur((r - l).astype(np.float32), (1, 25)), 1), 0, 1); u = u if (z[1].start + z[1].stop) / 2 < W / 2 else 1 - u; return ss(.10, .78, u) * (1 - .55 * ss(.86, 1.02, u))
    def where(b): y, x = np.nonzero(b); return np.s_[max(y.min() - 40, 0):y.max() + 40, max(x.min() - 40, 0):x.max() + 40]
    for c in '123456789': b, d = of('体_裙' + c), of('白_裙' + c); z = where(b); o = s * air; o[z] = np.where(b[z], round_(b, z), o[z]); d = d | b; w = np.where(d, m * 1.02 + (.030 + .075 * o) * (.40 + .8 * gl(1920, 1150, 900, 420)), w)
    for c in 'EADBC':
        q, b = of('白_裙' + c), of('体_裙' + c); v = np.where(q, np.clip(air ** 1.6 * (.04 + .86 * s ** 1.35 + .20 * f), 0, 1), 0).astype(np.float32); top = {'A': .56, 'C': .52, 'B': .50}.get(c, .46); w = np.where(q, .007 + top * .80 * v ** 1.2, w)
        S, C = along(D, ids, v ** 1.5, 420, (30, 230), g); t = v[C[:, 1], C[:, 0]]; w = chalk(w, S, v=top * np.clip(t * 1.05 + g.normal(0, .05, len(S)), .03, 1), on=smooth, mask=q, wide=g.uniform(2.5, 7, len(S)), press=.62, soft=.30, alpha=.62, head=.25, tail=.45, streak=.38, cell=2.4); S, C = along(D, ids, v ** 3, 150, (40, 260), g); t = v[C[:, 1], C[:, 0]]; w = chalk(w, S, v=np.clip(top * 1.15 * t, 0, .62), mask=q, wide=g.uniform(2, 5, len(S)), press=.30 + .45 * t, soft=.17, alpha=.85, head=.2, tail=.4, streak=.35, cell=2.2)
        z = where(b); w[z] = np.where(b[z], .012 + top * .74 * round_(b, z) * (1 + .10 * hand_[z]), w[z])
    return w


# ---------- 三、八音盒、两边的塔：花样照着现在戏台上的来，只挑最亮的那几道棱 ----------
LOOK = os.environ.get('TAILOR_NOW', '/mnt/project-files/art-tools/boss-arenas/裁缝/真布_12-26/整台_停着.png')          # 现在的戏台，同一个镜头
def _look():
    """现在的戏台上每一道棱有多亮、朝哪边走。返回 (棱, 横, 竖)。"""
    a = cv2.resize(cv2.cvtColor(cv2.imread(LOOK), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_CUBIC); return np.concatenate([np.clip(cv2.GaussianBlur(a, (0, 0), 2) - blur(a, 14), 0, 1)[..., None], edge(a)], -1)
_k = keep('照着', _look); RIDGE, RD = _k[..., 0], _k[..., 1:]
def carve(w, who, v, k, g, long=(14, 150), wide=(1.6, 5.0), top=.30, on=paper, low=.03):
    """雕花、线脚、棱：顺着棱一笔一笔擦。v：每个像素多想要一笔。"""
    v = np.where(who, np.clip(v, 0, 1), 0).astype(np.float32); one = np.where(who, 1, 0).astype(ids.dtype); S, C = along(RD, one, v, k, long, g, 6.0); q = v[C[:, 1], C[:, 0]]; return chalk(w, S, v=low + (top - low) * q * g.uniform(.6, 1.2, len(S)), mask=who, on=on, wide=g.uniform(*wide, len(S)) * (.7 + .5 * q), press=.22 + .55 * q, soft=.15, alpha=.88, head=.2, tail=.35, streak=.34, cell=2.2)
def box(w, m):
    """八音盒：黑漆，棱上擦着银光，蜡从肚子底下淌下来。"""
    g = np.random.default_rng(37); back = w; b = of('盒'); ox = xx - 1640; wax = b & (((ox > 326) & (ox < 432) & (yy > 452 + 26 * noise(22, 61))) | ((ox > 300) & (ox < 338) & (yy > 484 + 10 * noise(9, 62)))) & ~of('盒_轮'); s = lit(-.45, -.45, .77); w = np.where(b, .0045 + .022 * s ** 2, w); wheel = of('盒_轮'); w = carve(w, b & ~wax & ~wheel, np.clip(RIDGE * 6 - .16, 0, 1) ** 1.4, 1100, g, (12, 120), (1.1, 3.4), .40); w = np.where(of('盒_轮_0', '盒_芯'), back * .84, w)          # 轮子中间是空的，看得见后头的墙
    r1, r2 = of('盒_轮_1'), of('盒_轮_2'); q = lit(-.70, -.40, .60); w = np.where(r1, .012 + .30 * np.clip(q * 1.2 - .1, 0, 1) ** 1.5 * (1 + .25 * hand_), w); w = np.where(r2, .010 + .26 * q ** 1.3, w); S, C = along(D, ids, r1 * np.clip(q * 1.3 - .3, 0, 1) ** 2, 90, (30, 130), g); w = chalk(w, S, v=.46, mask=r1, wide=g.uniform(2, 4.5, len(S)), press=.62, soft=.17, alpha=.85, head=.2, tail=.4, streak=.3, cell=2.2)
    v = np.where(wax, np.clip(.30 + .85 * lit(-.6, -.55, .3) * AIR, 0, 1), 0); return white(w, m, wax, v, 260, (24, 190), (2, 6), g, top=.52, floor=.03)
def towers(w, m):
    """两边的塔：整块留黑，朝着台心的柱子和拱上蹭出几道，越往外越没有。"""
    g = np.random.default_rng(41); air = np.clip(AIR, 0, 1); t = of('木_塔', '暗_塔', '铁_'); s = side(.42, -.35); near = np.interp(np.abs(xx - W / 2), (1440, 1530, 1660, 1920), (1.0, .72, .30, .06)) * np.interp(yy[:, 0], (0, 420, 1200, 1700, 1820), (.22, .70, 1.0, .85, .5))[:, None]; w = np.where(t, .0036 + .020 * np.clip(s * 1.3 - .3, 0, 1) ** 1.5 * air ** 2 * near, w); return carve(w, t, np.clip(RIDGE * 9 - .26, 0, 1) * near ** 1.4, 760, g, (24, 190), (1.5, 4.6), .22)


# ---------- 四、台面、台口、工作台 ----------
def floor(w, m):
    """台面：磨亮的黑石头，大窗在上头拖成一道长长的光，横着一笔一笔擦。缝断断续续，不画成棋盘。"""
    g = np.random.default_rng(43); f = of('地'); k0 = gl(1920, 1700, 330, 200); wide = gl(1920, 1700, 1250, 190); w = np.where(f, .022 + .115 * wide + .13 * k0, w); k = 640; x, y = 1920 + g.normal(0, 1, k) * g.choice((260, 760), k, p=(.45, .55)), 1656 + 198 * g.beta(1.0, 1.05, k); l = g.uniform(110, 620, k) * np.interp(y, (1656, 1856), (.35, 1.15)); q = np.abs(x - 1920) / np.interp(y, (1656, 1856), (190, 420)); v = np.interp(q, (0, .8, 1.6, 3.5, 6), (.46, .34, .17, .10, .04)); w = chalk(w, np.c_[x - l / 2, y, x + l / 2, y + g.normal(0, 1, k)], v=np.where(g.random(k) < .36, v * .30, v * g.uniform(.75, 1.25, k)), mask=f, wide=np.interp(y, (1656, 1856), (1.4, 6.5)) * g.uniform(.5, 1.6, k), press=g.uniform(.28, .78, k), soft=.24, alpha=.72, head=.4, tail=.45, streak=.35, cell=2.4)
    return w
def apron(w, m):
    """台口：一条亮边，脚能踩到哪儿就到哪儿；底下全是黑的，只在上头蹭几下。"""
    g = np.random.default_rng(47); a = of('木_台'); w = np.where(a, .0035, w); q, u = cut(np.c_[np.linspace(0, W, 40), np.full(40, 1857.0)], 230, 8, g, .6); c = (q[:, 0] + q[:, 2]) / 2; w = chalk(w, q + [0, 2, 0, 2], v=.13 + .38 * np.exp(-((c - 1920) / 1150) ** 2), wide=g.uniform(4.0, 7.0, len(q)), press=g.uniform(.62, .95, len(q)), soft=.16, head=.06, tail=.10, streak=.22, cell=2.2)
    E = np.argwhere(border(ids) & a & (yy > 1872) & (np.roll(ids, 3, 0) != ids)); 
    if len(E): E = E[g.choice(len(E), min(420, len(E)), replace=False)]; f = np.exp(-((E[:, 1] - 1920) / 1150) ** 2) * ss(2120, 1880, E[:, 0].astype(float)); o = g.random(len(E)) < f * .24; E, f = E[o], f[o]; l = g.uniform(60, 240, len(E)); w = chalk(w, np.c_[E[:, 1] - l / 2, E[:, 0] + 6, E[:, 1] + l / 2, E[:, 0] + 6 + g.normal(0, 1.5, len(E))], v=.03 + .07 * f, mask=a, wide=g.uniform(3, 12, len(E)), press=g.uniform(.10, .38, len(E)), soft=.12, streak=.3, cell=3.0)
    return w
def strings(w, m):
    """吊着东西的线：从看不见的上头垂下来，碰到钩子收成一根，钩子上闪一下。"""
    g = np.random.default_rng(53); L, V, T = [], [], []; air_ = lambda a: L.append(a)
    for (hx, hy), (nx, ny), xs in (((472, 232), (474, 243), (459, 465, 476, 486)), ((586, 295), (587, 310), (577, 583, 589, 595)), ((767, 300), (768, 327), (751, 763, 771, 781)), ((926, 300), (928, 327), (916, 926, 934)), ((340, 375), (341, 393), (336, 343))):
        a = np.array(cam.pic(hx, hy)); L.append((np.stack([a, np.array(cam.pic(nx, ny))]), 1.5)); T.append(a); [L.append((np.stack([np.array(cam.pic(x, -4)), a]), r)) for x, r in zip(xs, g.uniform(.8, 1.5, len(xs)))]
    for c in '1234567': b = of('体_裙' + c); y, x = np.nonzero(b); o = x[y < y.min() + 6].mean(); L.append((np.array([[o + g.normal(0, 14), -8], [o, y.min()]]), .7))
    for a, b in (((607, 92), (645, -6)), ((636, 72), (634, -6)), ((693, 32), (697, -6)), ((712, 14), (712, -6)), ((731, 26), (729, -6))): L.append((np.stack([cam.pic(*a), cam.pic(*b)]), 1.7))
    a = draw([(q, np.full(len(q), r)) for q, r in L]) * ss(-.9, .5, noise(150, 63, stretch=.2) + .5 + gl(1920, 700, 900, 700)) * ss(-300, 500, yy); free = ~of('黑_幕', '黑_兜', '布_肩', '盒', '木_塔', '白_幕'); w = w + (np.maximum(w, .34) - w) * a * free * .75
    for x, y in T: k = .55 + .45 * g.random(); w = np.maximum(w, .85 * k * np.maximum(np.exp(-np.hypot(xx - x, yy - y) / 3.0), np.maximum(np.exp(-np.abs(xx - x) / 1.4 - np.abs(yy - y) / 13), np.exp(-np.abs(yy - y) / 1.2 - np.abs(xx - x) / 8)) * .8)); w = w + .05 * gl(x, y, 26, 26)
    return w


# ---------- 五、工作台上那盏小油灯：整间屋子只有它有火，也就只有它跟前有颜色 ----------
LAMP = np.float32([-6.23, -4.22, .20]); FLAME = at(*LAMP)
def lamplight(img):
    g = np.random.default_rng(59); d = p - LAMP; r = np.linalg.norm(d, axis=-1); e = np.clip(-(n * d).sum(-1) / np.maximum(r, 1e-3), 0, 1) * .8 + .2; e = np.where(hit, e / (1 + (r / .62) ** 2), 0).astype(np.float32); own = np.zeros((H, W, 3), np.float32); c = lambda q, h: own.__setitem__(q, rgb(h)); c(of('木_桌'), 'b06a34'); c(of('白_裁'), 'f0c98a'); c(of('铜'), 'e8ad48'); c(of('银'), 'e9dcc0'); c(of('线_头'), 'c9402f'); c(of('木_塔', '铁', '暗'), '9a7a58'); c(of('木_台'), '8c5a34'); c(of('地'), 'b08a5c')
    sp = np.stack([rgb(h) for h in ('b8382c', '2f5f8f', 'd09a35', '5d7f4a', 'c9772f', '7a3f6a')]); t = of('线_轴'); own[t] = sp[(per(ids, 71)[t] * 5.999).astype(int)]; near = of('木_桌', '白_裁', '铜', '银', '线', '玻'); e = np.where(of('白_裁'), .03 + .30 * gl(236, 1920, 150, 70) + .06 * gl(250, 1990, 170, 90), np.where(of('银'), .30 + .5 * lit(-.8, -.2, .3), e)); e = np.where(near, e, e * .55 * ss(700, 260, np.hypot(xx - FLAME[0], (yy - FLAME[1]) * 1.1))); v = np.clip(e, 0, 1); one = ids.copy()
    img = np.where(near[..., None], INK * .75 + own * (.60 * v ** 1.15 * (1 + .14 * hand_))[..., None], img)
    for k, wd, on, ps, al in ((1500, (4, 13), smooth, .62, .55), (1500, (2, 6), paper, .72, .9)):
        S, C = along(D, one, np.where(own.any(-1), v, 0) ** 1.1, k, (16, 170), g); q = v[C[:, 1], C[:, 0]]; col = own[C[:, 1], C[:, 0]] * np.clip(q * g.uniform(.65, 1.35, len(q)), 0, 1.1)[:, None]; lay(img, on, None, x0=S[:, 0], y0=S[:, 1], x1=S[:, 2], y1=S[:, 3], bend=S[:, 4], col=col, wide=g.uniform(*wd, len(S)), press=ps * np.clip(.25 + q, 0, 1.1), soft=.3 if on is smooth else .17, alpha=al, head=.25, tail=.4, streak=.35, cell=2.6)
    x, y = FLAME; fl = lambda a, b, dy=0: np.exp(-(np.abs((xx - x) / (a * np.clip(1.15 - (y + dy - yy) / (3.4 * b), .15, 1.3))) ** 2.4 + np.abs((yy - y - dy) / b) ** 2.4)); img = img + rgb('ff9a3c') * (.20 * gl(x, y, 70, 80) + .055 * gl(x, y, 230, 210))[..., None]; a = np.clip(fl(9, 21) * 1.3, 0, 1)[..., None]; img = img + (rgb('ffb648') * 1.1 - img) * a; a = np.clip(fl(5, 12, 4) * 1.3, 0, 1)[..., None]; img = img + (rgb('fff0c4') * 1.2 - img) * a
    glass = of('玻'); return img + rgb('ffd58a') * (glass * (.10 + .32 * ss(5, 1, away(border(np.where(glass, 1, 0))))))[..., None]


def quiet():
    w, m = hall(); say('后厅'); w = drapes(w, m); say('黑幕'); w = curtains(w, m); say('白幕'); w = gowns(w, m); say('衣裳'); w = box(w, m); w = towers(w, m); say('盒和塔'); w = floor(w, m); w = apron(w, m); w = strings(w, m); w = np.where(of('木_桌', '银', '铜', '玻', '线', '白_裁'), .004, w); say('台面'); return w
def tint(w): return INK + (CREAM * (1 + .03 * noise(260, 32))[..., None] - INK) * np.clip(w, 0, 1)[..., None]


def finish(img):          # 手画的直线不会笔直；纸纹透出来一点
    j = 1 - .8 * np.exp(-((yy - 1814) / 60) ** 2); img = cv2.remap(img, xx + 1.6 * noise(210, 81) + .6 * noise(34, 82), yy + j * (1.6 * noise(210, 83) + .6 * noise(34, 84)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return img * (1 + .11 * (.5 - paper))[..., None]


if __name__ == '__main__': q = quiet(); np.save(f'{layers.OUT}/静.npy', q.astype(np.float16)); img = finish(lamplight(tint(q))).astype(np.float32); np.save(f'{layers.OUT}/静色.npy', img.astype(np.float16)); say('灯'); save(img, '静')
