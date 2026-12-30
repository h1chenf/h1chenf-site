#!/usr/bin/env python3
"""吊桥、栈道、梯子、栏杆，一件一个函数：ropeways.py zc_sling12 [--form 只看形] [--size 2048] [--fine 2] [--rays 18] [--out 文件夹]
尺寸跟路和桥、崖壁和水岸对好的：左右一格 4 米，走的面 y = 0，路的正中 z = 0，z 朝镜头。"""
from joinery import *

pi = np.pi


def fit(k, r, w, front, back, top, worn=True, ends=True):
    """一块老板上该有的东西：头上裂的口子、节疤、绳子勒的沟、中间脚踩亮的、边上缺的。front、back 是两根底绳压在 t 的哪儿"""
    L, ha = w.L, w.ha
    for t in (back, front):
        w.groove(t, .020, .0045, 90)
        w.groove(t, .030, .0035, 270)
    if ends:
        for _ in range(r.integers(1, 3)):
            w.split(90 + r.uniform(-65, 65), L - r.uniform(.12, .5), L + r.uniform(.10, .3), r.uniform(.005, .012), r.uniform(.03, .06), int(r.integers(1, 99)))
        w.split(90 + r.uniform(-50, 50), -.15, r.uniform(.1, .45), r.uniform(.005, .010), .04, int(r.integers(1, 99)))
    for _ in range(r.integers(0, 3)):
        w.knot(r.uniform(.15, .9) * L, 90 + r.uniform(-60, 60), r.uniform(.012, .022))
    if worn:
        w.shine(90, L * .5 + r.uniform(-.08, .08), r.uniform(.28, .42), r.uniform(.7, 1.0), ha * r.uniform(.8, 1.3))
    if r.random() < .45:
        w.bite(r.choice([18, 162]) + r.uniform(-8, 8), r.uniform(.62, .97) * L, r.uniform(.05, .13), r.uniform(.018, .04), r.uniform(.03, .05), int(r.integers(1, 99)))
    return w


def lace(k, decks, line, rc, out, piece, cord='扎', sides=5, tol=None, seed=1, stop=()):
    """一根细绳沿着底绳一路扎过去：板缝里从底绳底下绕上来，斜着压过板面，到下一道缝再钻下去。
    decks = 从左到右每块板在这根底绳上的 (左边 x, 右边 x, 左沿多高, 右沿多高)；line(x) 是底绳正中；out = 外头朝哪边（1 朝镜头）；stop = 在哪几块后头断开"""
    r = np.random.default_rng(seed)
    q = k.cords[cord]['R']
    a = rc + q
    runs, now = [], []
    for j, (x0, x1, y0, y1) in enumerate(decks):
        z = line((x0 + x1) / 2)[2]
        gl = (decks[j - 1][1] + x0) / 2 if j and x0 - decks[j - 1][1] < .12 else x0 - .035
        gr = (decks[j + 1][0] + x1) / 2 if j + 1 < len(decks) and decks[j + 1][0] - x1 < .12 else x1 + .035
        cl, cr = line(gl), line(gr)
        j1, j2 = r.uniform(.030, .058), r.uniform(.030, .058)
        if not now:
            now += [cl + [0, a * .2, -out * a], cl + [-.004, -a, 0]]
        now += [cl + [.004, 0, out * a], [x0 - q * .5, (y0 + cl[1]) / 2, cl[2] + out * a * .85], [x0 + .010, y0 + q * .85, z + out * j1],
                [(x0 + x1) / 2, (y0 + y1) / 2 + q * .95, z + out * (j1 - j2) * .4], [x1 - .010, y1 + q * .85, z - out * j2], [x1 + q * .5, (y1 + cr[1]) / 2, cr[2] - out * a * .85], cr + [-.004, 0, -out * a], cr + [0, -a, 0]]
        far = decks[j + 1][0] - x1 if j + 1 < len(decks) else 9
        if far > .12:                                                # 这儿掉了板：绳子空着绕过去，或者断了头
            if j in stop or far > 8:
                runs.append((now, True)); now = []
            else:
                n = max(1, int(far / .11))
                for i in range(n):
                    c = line(x1 + (i + .5) * far / n)
                    d = r.uniform(0, .05)
                    now += [c + [-.02, -d * .4, out * a], c + [0, a, 0], c + [.02, 0, -out * a], c + [.035, -a - d, 0]]
    if now:
        runs.append((now, True))
    for p, torn in runs:
        e = np.asarray(p[-1], float)
        path = smooth(np.array(p, float), .012)
        tail = dangle(e, [.3, -1, out * .5], r.uniform(.14, .34), n=7, seed=int(r.integers(1, 999)), wob=.06)
        k.rope(join(path, tail), cord, piece, sides=sides, tol=tol, far=.3)
        k.fray(tail[-1], tail[-1] - tail[-2], cord, piece, n=2, long=.08, scale=.75, seed=int(r.integers(1, 999)))


def bent(p, r, much=.006, long=.5):
    """绷直的绳子也不是一条直线：每隔一截有一点弯"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(int(s[-1] / long), 2)
    off = r.normal(0, much, (n + 1, 3))
    off[0] = off[-1] = 0
    return p + np.stack([np.interp(s, np.linspace(0, s[-1], n + 1), off[:, i]) for i in range(3)], 1)


# ---------------- 吊桥 ----------------

def sling12(k):
    """跨 12 坠 0.6。原点在桥正中、两头路面那么高。_a 左桥头，_b 桥身，_c 右桥头"""
    r = np.random.default_rng(1207)
    RC, RH, RV = .046, .029, .0215
    k.cord('底', RC); k.cord('扶', RH, old=.7); k.cord('吊', RV, old=.8); k.cord('扎', .0145)
    S, drop = 6.0, .60
    top = lambda x: -drop * (1 - (x / S) ** 2)
    zc = lambda x: .54 + .62 * np.abs(x / S) ** 4
    foot = lambda out: (lambda x: np.array([x, top(x) - .055 - RC, out * zc(x)]))
    # ---- 板：宽窄、厚薄、哪几块没了，都是定好的
    # 一行一块：多宽、跟前一块隔多少、什么板、出什么事
    DECK = [(.30, .02, 'b', ''), (.22, .045, 'b', ''), (.27, .035, 'b', 'bite'), (.19, .05, 'h', ''), (.31, .04, 'b', ''), (.24, .06, 'b', 'snap'), (.21, .035, 'b', ''),
            (.28, .04, 'b', 'gone'), (.25, .05, 'b', ''), (.33, .035, 'b', 'split'), (.20, .055, 'b', ''), (.23, .04, 'h', ''), (.29, .035, 'b', 'half'), (.22, .05, 'b', ''),
            (.26, .04, 'b', ''), (.18, .06, 'b', 'low'), (.31, .035, 'b', ''), (.24, .045, 'b', 'bite'), (.27, .05, 'b', ''), (.21, .035, 'h', ''), (.30, .05, 'b', 'snap'), (.25, .04, 'b', ''),
            (.28, .045, 'b', 'gone'), (.24, .03, 'b', 'gone'), (.22, .05, 'b', 'tilt'), (.32, .035, 'b', ''), (.20, .05, 'b', ''), (.26, .04, 'b', 'hang'), (.23, .05, 'b', ''), (.29, .04, 'b', 'split'), (.19, .055, 'b', ''),
            (.25, .035, 'h', ''), (.31, .045, 'b', ''), (.22, .05, 'b', 'gone'), (.27, .04, 'b', ''), (.24, .045, 'b', 'snap'), (.21, .04, 'b', ''), (.30, .05, 'b', '')]
    total = sum(w + g for w, g, *_ in DECK) - DECK[0][1]
    fix = (11.52 - total) / (len(DECK) - 1)                              # 缝匀着添一点，正好铺满
    x, front, back = -5.76, [], []
    for i, (wd, gap, kind, event) in enumerate(DECK):
        x += (gap + fix) if i else 0
        c, x = x + wd / 2, x + wd
        if event in ('gone', 'hang'):
            continue
        h = r.uniform(.040, .076)
        roll, yaw = r.normal(0, .040), r.normal(0, .038)
        if event == 'tilt': roll = .16
        if event == 'low': h = .040
        sl = 2 * drop * c / S ** 2 + roll
        up = np.array([-np.sin(sl), np.cos(sl), 0])
        lz = zc(c) + r.uniform(.11, .25)
        z0, z1 = -lz + r.normal(0, .03), lz + r.normal(0, .055)
        end, ex = (SAWN, 0) if r.random() < .6 else (AXED, .02)
        if event == 'snap': end, ex, z1 = SNAPPED, .15, z1 - .06
        if event == 'half': end, ex, z1 = SNAPPED, .24, .12                 # 前半截没了，只剩后头一半
        y = foot(1)(c)[1] + RC
        kw = dict(e0=int(r.choice([SAWN, AXED, ROTTEN])), x0=.02, e1=end, x1=ex, la1=r.normal(0, .06), lb1=r.normal(0, .10), twist=r.normal(0, .035), bowb=r.normal(-.008, .010), bowa=r.normal(0, .010),
                  tone=r.uniform(.72, 1.12), soak1=r.uniform(.4, .9), soak1l=r.uniform(.06, .22), soak0=.8, soak0l=.2, rot=r.choice([0, 0, .15, .35]), seed=i + 1, pitha=r.uniform(-.06, .06), pithb=r.uniform(-.12, .03), warm=r.uniform(0, .5))
        if kind == 'h':                                                  # 劈开的小树干，平的朝上
            R = wd / 2
            p = k.wood((c - yaw * lz, y + .042 - .3 * .8 * R, z0), (c + yaw * lz, y + .042 - .3 * .8 * R, z1), up, wd, .8 * wd, 'b', 260, (.36, 1, 1), kind=HALF, wane=.07, edge=.012, facet=.0015, **kw)
        else:
            p = k.wood((c - yaw * lz, y + h / 2, z0), (c + yaw * lz, y + h / 2, z1), up, wd, h, 'b', 190 if end != SNAPPED else 330, (.36, 1, 1), cup=r.normal(.003, .007), wane=r.uniform(.008, .022), edge=r.uniform(.008, .016), **kw)
        zf, zb = zc(c), -zc(c)
        fit(k, r, p, min(zf - z0, p.L - .05), zb - z0, 0)
        if event == 'split': p.split(90 + 8, .35 * p.L, p.L + .5, .016, .075, 7)
        if event == 'bite': p.bite(20, p.L * .93, .16, .06, .06, 5)
        # 这块板压在两根底绳上的左右两沿有多高
        ytop = lambda xx: y + (.042 if kind == 'h' else h) + np.tan(sl) * (xx - c)
        edge = wd / 2 * .96
        if event != 'half': front.append((c - edge, c + edge, ytop(c - edge), ytop(c + edge)))
        back.append((c - edge, c + edge, ytop(c - edge), ytop(c + edge)))
    # ---- 底绳
    xs = np.linspace(-6.0, 6.0, 121)
    posts = heads12(k, r)
    for out, name in ((1, 'front'), (-1, 'back')):
        mid = np.array([foot(out)(v) for v in xs]) + np.array([0, 1, 0]) * 0
        L, R_ = posts[name]
        l = L.loop(L.yt(-.02), RC, turns=2.6, start=pi / 2 - .6 * 2 * pi, pitch=RC * 2.02, n=26)[::-1]
        q = R_.loop(R_.yt(-.10), RC, turns=3.3, start=pi / 2, pitch=RC * 2.02, n=26)
        lead = smooth(np.array([l[0], (l[0] + mid[0]) / 2 + [0, -.015, 0], mid[0], mid[3]]), .03)
        tailr = smooth(np.array([mid[-4], mid[-1], (mid[-1] + q[0]) / 2 + [0, -.015, 0], q[0]]), .03)
        path = np.concatenate([l[::-1], lead[1:], mid[4:-4], tailr[:-1], q])
        k.rope(path, '底', 'b', sides=8)
        for e, d, s in ((l[-1], l[-1] - l[-2], 1), (q[-1], q[-1] - q[-2], 2)):       # 绳头搭下来，散了
            t = dangle(e, d, .42 if out > 0 else .25, n=8, stiff=.5, seed=s + 5 * (out > 0), wob=.03)
            pc = 'a' if s == 1 else 'c'
            k.rope(t, '底', pc, sides=8)
            k.fray(t[-1], t[-1] - t[-2], '吊', pc, n=4, long=.24, scale=.95, seed=s * 7 + out)
    lace(k, front, foot(1), RC, 1, 'b', seed=3, stop=())
    lace(k, back, foot(-1), RC, -1, 'b', sides=4, tol=.007, seed=4)
    # ---- 扶手绳：后头那根高，跟桥身一样往下坠；前头那根松了，垂得低
    hang = {}
    for out, name, mid_y, end_y, knots, lean in ((-1, 'back', top(0) + 1.02, .86, [-5.1, -3.95, -2.5, -1.35, .1, 1.35, 2.95, 4.05, 5.2], 0.0), (1, 'front', top(0) + .50, .66, [-4.55, -2.05, .75, 4.4], -.09)):
        L, R_ = posts[name]
        l = L.loop(L.yt(end_y + .01), RH, turns=4.4, start=pi / 2 - .4 * 2 * pi, pitch=RH * 2.02, n=24)[::-1]
        q = R_.loop(R_.yt(end_y - .03), RH, turns=3.7, start=pi / 2, pitch=RH * 2.02, n=24)
        line = lambda x: np.array([x, mid_y + (end_y - mid_y) * (x / 7.0 - lean * (1 - (x / 7.0) ** 2)) ** 2 + r.normal(0, .010), out * (.62 + .60 * abs(x / 7.0) ** 3)])
        keys = [l[0]] + [line(x) for x in knots] + [q[0]]                       # 吊绳把它往下拽出一个个小角，角和角之间绷着、微微坠
        spans = [sag(a, b, (.016 if out < 0 else .030) * np.linalg.norm(b - a) * r.uniform(.6, 1.5), n=16) for a, b in zip(keys[:-1], keys[1:])]
        mid = join(*spans)
        path = np.concatenate([l[::-1], mid[1:-1], q])
        k.rope(path, '扶', 'b', sides=6)
        for e, d, s in ((l[-1], l[-1] - l[-2], 1), (q[-1], q[-1] - q[-2], 2)):
            t = dangle(e, d, r.uniform(.3, .55), n=9, stiff=.22, seed=s + 11 * (out > 0), wob=.03)
            pc = 'a' if s == 1 else 'c'
            k.rope(t, '扶', pc, sides=6)
            k.fray(t[-1], t[-1] - t[-2], '扎', pc, n=3, long=.18, scale=.95, seed=s * 5 + out)
        hang[name] = lambda x, m=mid: np.array([x, np.interp(x, m[:, 0], m[:, 1]), np.interp(x, m[:, 0], m[:, 2])])
        for j, kx in enumerate(knots):
            a, b = hang[name](kx), foot(out)(kx + r.uniform(-.05, .05))
            broken = (name, j) in (('back', 6), ('front', 2))
            up = coil(a, [1, 0, 0], RH + RV, 2.2, RV * 2.05, start=pi * (.1 if out > 0 else 1.1), n=9)
            if broken:                                                    # 断了：从扶手绳上耷拉下来一截
                t = dangle(up[-1], [.1, -1, 0], .44 if out < 0 else .30, n=9, seed=30 + j, wob=.05)
                k.rope(join(up, t), '吊', 'b', sides=5)
                k.fray(t[-1], t[-1] - t[-2], '扎', 'b', n=3, long=.15, scale=.78, seed=40 + j)
                continue
            dn = coil(b, [1, 0, 0], RC + RV, 1.7, RV * 2.05, start=pi * (.55 if out > 0 else 1.45), n=9)
            mid2 = (up[-1] + dn[0]) / 2 + np.array([r.normal(0, .012), 0, out * .02])
            t = dangle(dn[-1], [r.uniform(-.4, .4), -1, out * .3], r.uniform(.08, .30), n=5, seed=50 + j, wob=.06)
            k.rope(join(up, smooth(np.array([up[-1], mid2, dn[0]]), .04), dn, t), '吊', 'b', sides=5)
    # ---- 耷拉着的那块板：前头一道绳扣还拴着它
    c = foot(1)(3.10)
    a, b = c + [.02, -.17, .035], c + [-.13, -1.36, .10]
    p = k.wood(a, b, (.30, 0, 1), .25, .052, 'b', 330, (1, 1, 1), e0=AXED, x0=.02, e1=SNAPPED, x1=.17, wane=.016, cup=.006, seed=61, soak1=.9, soak1l=.5, tone=.9, twist=.12)
    p.split(85, .55, 1.6, .010, .05, 3).split(100, -.2, .35, .008, .05, 4).knot(.42, 100, .020).groove(.115, .03, .006).groove(.92, .024, .004, 90).stain(90, .13, .6, .02, .03)
    lp = p.loop(.115, .0145, turns=2.3, start=.4, pitch=.029, n=14)
    up = coil(c + [.03, 0, 0], [1, 0, 0], RC + .0145, 2.2, .031, start=pi * .5, n=10)
    k.rope(join(lp[::-1], smooth(np.array([lp[0], (lp[0] + up[0]) / 2 + [.01, 0, .02], up[0]]), .02), up), '扎', 'b', sides=5)


def heads12(k, r):
    """两头的拴绳桩：四根都不一样"""
    lf = k.wood((-6.90, -.80, 1.27), (-7.30, 1.13, 1.32), (0, 0, 1), .30, None, 'a', 560, kind=ROUND, wane=.10, facet=.002, e1=ROTTEN, x1=.05, sa=.88, soak0=1, soak0l=.75, seed=71, tone=.92, bowa=.02)
    lf.split(75, .95, 2.1, .020, .10, 1).split(128, .35, 1.3, .010, .06, 2).split(30, .2, 1.0, .009, .05, 3).knot(1.18, 118, .026).groove(1.47, .09, .011).groove(.78, .13, .008)
    lb = k.wood((-7.00, -.70, -1.27), (-7.46, 1.27, -1.31), (0, 0, 1), .25, None, 'a', 460, kind=ROUND, wane=.09, facet=.002, e1=AXED, x1=.05, sa=.90, soak0=1, soak0l=.6, seed=72, tone=1.0, bowa=-.015)
    lb.split(95, 1.2, 2.3, .014, .08, 4).split(60, .4, 1.4, .009, .06, 5).knot(1.05, 70, .022).groove(1.58, .10, .009).groove(.72, .13, .008)
    rf = k.wood((6.93, -.80, 1.26), (7.42, 1.16, 1.34), (0, 0, 1), .235, .235, 'c', 460, kind=HEWN, edge=.022, wane=.05, facet=.004, e1=SNAPPED, x1=.10, soak0=1, soak0l=.7, seed=73, tone=.95)
    rf.split(80, .5, 1.95, .014, .08, 6).split(110, .1, .9, .009, .05, 7).mortise(1.62, .01, .055, .032).knot(1.12, 60, .020).groove(1.42, .09, .009).groove(.76, .15, .008)
    rb = k.wood((7.02, -.70, -1.27), (7.35, 1.36, -1.32), (0, 0, 1), .27, None, 'c', 460, kind=ROUND, wane=.12, facet=.002, e1=ROTTEN, x1=.07, sa=.80, soak0=1, soak0l=.6, seed=74, tone=1.05, bowa=.03)
    rb.split(70, .9, 2.2, .016, .09, 8).split(120, .3, 1.2, .009, .05, 9).knot(.95, 105, .024).groove(1.58, .09, .009).groove(.68, .15, .008)
    for p in (lf, lb, rf, rb):                                            # 走的面上多高 → 这根桩上的 t
        p.__dict__['yt'] = (lambda y, p=p: (y - p.Oy) / p.Ty)
    return dict(front=(lf, rf), back=(lb, rb))


# ---------------- 栈道 ----------------

WALL = -1.30                                                             # 后头崖壁面在 z 多少；梁伸进去到 -1.9


def gallery_strut(k):
    """完整的一段栈道，4 米。原点在这一段正中、走的面上。两根梁从崖里伸出来，斜撑从底下顶着，梁上顺着搁两根长木，长木上横铺板"""
    r = np.random.default_rng(402)
    k.cord('捆', .0225, old=.7); k.cord('扎', .0145)
    N, FR = 'a', (.42, 1, 1)
    # 梁：一根圆的，一根砍方的，头都朝镜头
    b1 = k.wood((-1.24, -.360, -1.92), (-1.17, -.318, .96), (0, 1, 0), .255, None, N, 620, FR, kind=ROUND, wane=.08, facet=.002, e1=SAWN, lb1=.12, la1=-.05, pitha=.014, pithb=-.010, soak1=.75, soak1l=.10, soak0=.9, soak0l=.7, bowb=.012, tone=.95, seed=81)
    b1.split(200, 2.35, 3.4, .013, .10, 1).split(75, 2.0, 3.3, .010, .08, 2).split(320, 2.5, 3.2, .008, .07, 3).knot(2.2, 150, .024)
    b2 = k.wood((1.06, -.345, -1.92), (1.13, -.315, .83), (0, 1, 0), .235, .225, N, 620, FR, kind=HEWN, edge=.020, wane=.05, facet=.0045, e1=ROTTEN, x1=.035, pitha=-.03, pithb=.02, soak1=1, soak1l=.25, soak0=.9, soak0l=.7, rot=.25, tone=.88, seed=82)
    b2.split(260, 1.9, 3.3, .016, .11, 4).split(20, 2.1, 3.1, .009, .07, 5).bite(225, 2.70, .13, .05, .09, 3)
    # 斜撑：脚蹬在崖里，头顶在梁底下
    s1 = k.wood((-1.64, -1.66, -1.90), (-1.21, -.415, .50), (0, 0, 1), .175, None, N, 460, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e1=AXED, x1=.03, sa=.9, soak0=1, soak0l=.8, bowb=.03, seed=83, tone=.92)
    s1.split(80, .9, 2.0, .010, .06, 6).knot(1.35, 100, .020).knot(1.9, 40, .015).groove(2.42, .06, .008)
    s2 = k.wood((1.47, -1.52, -1.90), (1.12, -.405, .40), (0, 0, 1), .165, .165, N, 460, (1, 1, 1), kind=HEWN, edge=.018, wane=.05, facet=.004, e1=AXED, x1=.03, soak0=1, soak0l=.9, seed=84, tone=1.0)
    s2.split(95, .5, 1.9, .011, .06, 7).split(60, 1.6, 2.7, .008, .05, 8).knot(1.1, 70, .018).groove(2.28, .06, .008)
    # 长木：前头那根天生带一点弯，头上伸出去一截；后头那根短一点
    l1 = k.wood((-2.12, -.138, .57), (1.94, -.132, .585), (0, 1, 0), .165, None, N, 620, (1, 1, 1), kind=ROUND, wane=.09, facet=.002, e0=SNAPPED, x0=.10, e1=SAWN, la1=.1, bowb=-.012, bowa=.02, seed=85, tone=1.02, soak=.1)
    l1.split(265, .5, 2.3, .010, .06, 9).split(290, 2.0, 3.7, .009, .05, 10).knot(1.6, 280, .020).knot(3.05, 255, .017).groove(.92, .05, .006, 270).groove(3.25, .05, .006, 270)
    k.wood((-1.96, -.140, -.74), (2.08, -.135, -.72), (0, 1, 0), .155, None, N, 260, (.6, .8, .8), kind=ROUND, wane=.08, facet=.002, e0=SAWN, e1=AXED, x1=.03, seed=86, tone=.9)
    # 梁头上的木销：挡着长木不让它滚下去
    k.wood((-1.185, -.52, .755), (-1.17, -.035, .775), (0, 0, 1), .052, .046, N, 130, (1, 1, 1), kind=HEWN, edge=.008, wane=.04, facet=.003, e0=AXED, x0=.02, e1=ROTTEN, x1=.02, seed=87, tone=1.1)
    # 板：两米长，端头朝镜头，长长短短
    DECK = [(.26, 0, 'b', ''), (.31, .018, 'b', ''), (.19, .030, 'b', 'low'), (.28, .020, 'b', 'bite'), (.23, .026, 'h', ''), (.33, .022, 'b', ''), (.21, .035, 'b', 'snap'), (.27, .025, 'b', 'gone'), (.24, .020, 'b', ''),
            (.30, .030, 'b', 'long'), (.18, .022, 'b', ''), (.25, .028, 'b', 'new'), (.29, .020, 'b', 'split'), (.22, .036, 'b', ''), (.26, .02, 'h', '')]
    fix = (3.97 - sum(w + g for w, g, *_ in DECK)) / (len(DECK) - 1)
    x = -1.985
    for i, (wd, gap, kind, ev) in enumerate(DECK):
        x += gap + (fix if i else 0)
        c, x = x + wd / 2, x + wd
        if ev == 'gone': continue
        h = r.uniform(.045, .068) if ev != 'low' else .036
        z1 = .80 + r.normal(0, .055) + (.13 if ev == 'long' else 0)
        z0 = -1.22 + r.uniform(0, .05)
        end, ex = (SAWN, 0) if r.random() < .55 else (AXED, .022)
        if ev == 'snap': end, ex, z1 = SNAPPED, .17, .56
        yaw, roll = r.normal(0, .020), r.normal(0, .016)
        kw = dict(e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .07), lb1=r.normal(0, .10), twist=r.normal(0, .03), bowb=r.normal(-.004, .006), bowa=r.normal(0, .010), tone=r.uniform(.72, 1.10) if ev != 'new' else 1.35, warm=r.uniform(0, .5),
                  soak1=r.uniform(.5, .95) if ev != 'new' else .2, soak1l=r.uniform(.08, .28), soak0=.9, soak0l=.5, rot=r.choice([0, .1, .3]), seed=100 + i, pitha=r.uniform(-.07, .07), pithb=r.uniform(-.13, .03))
        up = (-np.sin(roll), np.cos(roll), 0)
        if kind == 'h':
            R = wd / 2
            y = -.055 + .042 - .24 * R
            p = k.wood((c - yaw, y, z0), (c + yaw, y, z1), up, wd, .8 * wd, N, 280, (.36, 1, 1), kind=HALF, wane=.07, edge=.012, facet=.0015, **kw)
            for z in (.575, -.73):
                p.house(270, z - z0, .085, .055)
        else:
            y = -.055 + h / 2
            p = k.wood((c - yaw, y, z0), (c + yaw, y, z1), up, wd, h, N, 200 if end != SNAPPED else 340, (.36, 1, 1), cup=r.normal(.003, .006), wane=r.uniform(.008, .020), edge=r.uniform(.008, .016) if ev != 'new' else .006, **kw)
        t = .575 - z0
        for _ in range(r.integers(1, 4)):
            p.split(90 + r.uniform(-70, 70), p.L - r.uniform(.15, .7), p.L + r.uniform(.1, .3), r.uniform(.005, .012), r.uniform(.03, .06), int(r.integers(1, 99)))
        if r.random() < .6: p.knot(r.uniform(.5, .92) * p.L, 90 + r.uniform(-50, 50), r.uniform(.012, .022))
        p.shine(90, p.L * .52, .45, r.uniform(.7, 1.0), wd * r.uniform(.4, .7))
        if ev != 'snap':
            for a in (-.27, .27):
                p.nail(90, t + r.normal(0, .012), a * wd + r.normal(0, .008), .012, .004)
                p.stain(90, t, t + r.uniform(.10, .24), a * wd, .016, .8)
        if ev == 'split': p.split(84, 1.1, p.L + .6, .018, .08, 7)
        if ev == 'bite': p.bite(160, p.L - .10, .15, .06, .05, 5)
    # 栏杆只剩两根桩：左边一根折了，右边一根歪着，还挂着半截绳
    p1 = k.wood((-1.72, -.36, .735), (-1.76, .56, .79), (0, 0, 1), .135, None, N, 420, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=AXED, x0=.02, e1=SNAPPED, x1=.17, seed=120, tone=.98, soak0=.8, soak0l=.3)
    p1.split(70, .3, 1.1, .010, .05, 1).knot(.42, 110, .016).groove(.23, .035, .006)
    p2 = k.wood((1.60, -.36, .735), (1.72, .93, .86), (0, 0, 1), .15, None, N, 460, (1, 1, 1), kind=ROUND, wane=.11, facet=.002, e0=AXED, x0=.02, e1=AXED, x1=.05, sa=.86, seed=121, tone=.9, bowa=.03, soak0=.8, soak0l=.3)
    p2.split(100, .7, 1.7, .012, .06, 2).split(60, .1, .8, .008, .05, 3).knot(.85, 60, .020).groove(1.10, .07, .009).groove(.23, .035, .006)
    for p, s0 in ((p1, .3), (p2, 1.2)):                                   # 桩脚绑在前头那根长木上
        q = p.loop(.235, .0145, turns=2.4, start=s0, pitch=.029, n=12)
        e = l1.loop(l1_t(l1, p), .0145, turns=2.2, start=pi * .9, pitch=.030, n=12)
        k.rope(q, '扎', N, sides=5)
        k.rope(e, '扎', N, sides=5)
    q = knot(p2, 1.08, .0225, 3.3, .046, start=pi * .9, n=18)
    t = dangle(q[-1], q[-1] - q[-2], .62, n=12, stiff=.16, seed=8, wob=.05)
    k.rope(join(q, t), '捆', N, sides=6)
    k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.16, scale=.8, seed=9)
    # 撑和梁交着的地方捆了几道
    for b, s, tb, ts, sd in ((b1, s1, 2.36, 2.46, 1), (b2, s2, 2.24, 2.30, 2)):
        q = b.loop(tb, .0225, turns=3.2, start=pi * (.2 + .3 * sd), pitch=.047, n=16)
        t = dangle(q[-1], [r.uniform(-.3, .3), -1, .2], .30 + .16 * sd, n=8, seed=20 + sd, wob=.05)
        k.rope(join(q, t), '捆', N, sides=6)
        k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.14, scale=.8, seed=30 + sd)
        k.rope(s.loop(ts - .10, .0225, turns=2.2, start=.5, pitch=.046, n=14), '捆', N, sides=6)


def l1_t(l, p):                                                           # 桩 p 靠着长木 l 的哪儿
    return float((p.at(.22)[0] - l.Ox) / l.Tx)


# ---------------- 梯子 ----------------

def ladder_log(k):
    """独木梯：一根粗树干，一左一右砍出踏脚的豁口，豁口叫脚磨亮了；头上是个天生的杈，断了一枝；脚上还带着一截根。
    原点在梯脚正中的地面上，头往后靠（z 往里）"""
    k.cord('捆', .0215, old=.8); k.cord('扎', .0145)
    t = k.wood((-.06, -.12, .42), (.17, 3.16, -.26), (0, 0, 1), .355, None, 'a', 2400, (1, 1, 1), kind=ROUND, sa=.68, wane=.11, facet=.0025, flare=.34, e0=ROTTEN, x0=.03, e1=SNAPPED, x1=.22, bowa=.065, wava=.045, bowb=-.03, twist=.15, soak0=1, soak0l=.55, tone=1.0, seed=140, pitha=.01, pithb=.006)
    for i in range(9):                                                   # 豁口：左一个右一个，底下的踩得最深
        ang = 90 + (58 if i % 2 else -56) + (7, -5, 3, -8, 6, 0, -4, 8, -3)[i]
        t.chop(ang, .42 + .312 * i + (0, .02, -.015, .01, .025, -.01, .015, 0, -.02)[i], (.128, .122, .125, .112, .115, .104, .100, .092, .070)[i], (.23, .20, .24, .19, .21, .20, .17, .19, .12)[i], .10)
        t.shine(ang + (70 if i % 2 else -70), .56 + .312 * i, .09, .7, .05)
    t.split(268, .5, 3.0, .016, .10, 2).split(80, 2.75, 3.7, .013, .08, 3).split(100, -.2, .36, .010, .07, 4).split(20, 1.2, 1.9, .009, .06, 5).knot(1.12, 95, .026).knot(2.36, 80, .022).knot(1.76, 100, .017)
    f = k.wood((.08, 2.58, -.12), (-.26, 3.46, -.36), (0, 0, 1), .195, None, 'a', 460, (1, 1, 1), kind=ROUND, sa=.66, wane=.12, facet=.002, e0=SAWN, e1=AXED, x1=.05, bowa=-.045, seed=141, tone=1.0)
    f.split(80, .3, 1.2, .010, .05, 5).knot(.42, 120, .016)
    # 根：从根颈上斜着扎进地里，露出来的只有一小截，左边那条粗
    for (x0, y0, z0), (x1, y1, z1), w0, bw, sd in (((-.02, .20, .34), (-.36, -.20, .56), .185, .05, 142), ((.03, .17, .33), (.31, -.20, .42), .15, .045, 143), ((.00, .16, .40), (.05, -.22, .72), .17, .05, 144), ((-.03, .14, .27), (-.22, -.20, .02), .13, .03, 145)):
        k.wood((x0, y0, z0), (x1, y1, z1), (0, 1, 0), w0, None, 'a', 220, (1, 1, 1), kind=ROUND, sa=.50, wane=.17, facet=.002, e0=ROTTEN, x0=.02, e1=SAWN, bowb=bw, soak=.75, seed=sd, tone=.82)
    # 杈底下拴过的绳子，剩一截搭下来
    q = knot(t, 2.66, .0215, 3.2, .044, start=pi * .75, n=20)
    e = dangle(q[-1], q[-1] - q[-2], .78, n=14, stiff=.20, seed=5, wob=.05)
    k.rope(join(q, e), '捆', 'a', sides=6)
    k.fray(e[-1], e[-1] - e[-2], '扎', 'a', n=3, long=.17, scale=.78, seed=6)


# ---------------- 栏杆 ----------------

def fence_rope(k):
    """三根高矮不一的歪木桩，一根粗绳搭过去，中间断了一截拖在地上。4 米，原点在正中地面上"""
    k.cord('粗', .037, old=.7, dirt=.6); k.cord('扎', .0165)
    p1 = k.wood((-1.66, -.35, .02), (-1.94, 1.24, .12), (0, 0, 1), .175, None, 'a', 620, (1, 1, 1), kind=ROUND, wane=.11, facet=.0025, e1=AXED, x1=.07, la1=.25, sa=.86, bowa=.03, soak0=1, soak0l=.75, seed=160, tone=1.0)
    p1.split(82, .55, 1.7, .013, .07, 1).split(120, .2, .95, .009, .05, 2).split(30, .8, 1.6, .008, .05, 3).knot(.78, 62, .021).knot(1.22, 118, .016).groove(1.14, .11, .010).groove(.60, .03, .006)
    p2 = k.wood((.06, -.35, -.02), (.20, .76, .03), (0, 0, 1), .195, None, 'a', 620, (1, 1, 1), kind=ROUND, wane=.12, facet=.0025, e1=ROTTEN, x1=.06, sa=.92, bowa=-.02, rot=.35, soak0=1, soak0l=.7, soak1=.8, soak1l=.15, seed=161, tone=.88)
    p2.split(95, .35, 1.4, .020, .10, 4).split(40, .5, 1.3, .010, .06, 5).knot(.62, 130, .020).groove(.90, .07, .012)
    p3 = k.wood((1.60, -.35, -.03), (1.97, .97, .10), (0, 0, 1), .155, .150, 'a', 620, (1, 1, 1), kind=HEWN, edge=.016, wane=.06, facet=.0045, e1=SNAPPED, x1=.11, soak0=1, soak0l=.75, seed=162, tone=1.05)
    p3.split(100, .4, 1.5, .012, .06, 6).split(55, .9, 1.7, .009, .05, 7).knot(.70, 80, .018).groove(1.00, .10, .010)
    # 左边一段：从左桩绷到中间那根，绕一圈，断头搭下来拖在地上
    a = p1.loop(1.14, .037, turns=2.6, start=pi / 2 - .6 * 2 * pi, pitch=.075, n=26)
    b = p2.loop(.90, .037, turns=1.5, start=pi / 2, pitch=.080, n=26)
    d = b[-1]
    k.rope(np.concatenate([a, sag(a[-1], b[0], .17, 30, -.05)[1:-1], b, smooth(np.array([d, d + [.10, -.16, .16], d + [.17, -.42, .21], [d[0] + .23, .10, d[2] + .20], [d[0] + .33, .036, d[2] + .22], [d[0] + .52, .035, d[2] + .30]]), .02)[1:]]), '粗', 'a', sides=8)
    e = np.array([d[0] + .52, .036, d[2] + .30])
    k.fray(e, [1, 0, .35], '扎', 'a', n=4, long=.26, scale=1.05, seed=3, floor=0)
    t = dangle(a[0], a[0] - a[1], .42, n=9, stiff=.22, seed=4, wob=.03)
    k.rope(t, '粗', 'a', sides=8, cap=(False, True))
    k.fray(t[-1], t[-1] - t[-2], '扎', 'a', n=4, long=.20, scale=1.0, seed=5)
    # 右边一段：还拴在右桩上，顺着桩滑下来，在地上弯了两弯
    c = p3.loop(1.00, .037, turns=2.4, start=pi / 2 - .4 * 2 * pi, pitch=.075, n=26)[::-1]
    g = c[0]
    path = smooth(np.array([g, g + [-.13, -.10, .05], g + [-.25, -.36, .10], [g[0] - .33, .13, .20], [g[0] - .44, .037, .24], [g[0] - .62, .036, .33], [g[0] - .80, .036, .27], [g[0] - .90, .036, .10], [g[0] - 1.02, .036, .05], [1.02 - .38, .036, .12]]), .02)
    k.rope(np.concatenate([c[::-1], path[1:]]), '粗', 'a', sides=8)
    k.fray(path[-1], path[-1] - path[-2], '扎', 'a', n=4, long=.26, scale=1.05, seed=7, floor=0)


SETS = {'zc_sling12': sling12, 'zc_gallery_strut': gallery_strut, 'zc_ladder_log': ladder_log, 'zc_fence_rope': fence_rope}

if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('name'); a.add_argument('--form', action='store_true'); a.add_argument('--size', type=int, default=2048); a.add_argument('--fine', type=int, default=2)
    a.add_argument('--rays', type=int, default=18); a.add_argument('--out'); a.add_argument('--view', default='0,0.1,0,15'); a.add_argument('--turns', default='0'); a.add_argument('--png'); a.add_argument('--px', default='1500x700'); a.add_argument('--tilt', type=float, default=.055)
    o = a.parse_args()
    k = Kit(o.name)
    SETS[o.name](k)
    if o.form:
        k.gather(h=.02)
        x, y, z, v = map(float, o.view.split(','))
        k.look(o.png or '/tmp/work/%s_form.png' % o.name, (x, y, z), v, [float(t) for t in o.turns.split(',')], tuple(map(int, o.px.split('x'))), o.tilt)
        print('木料 %d 绳子 %d' % (len(k.woods), len(k.ropes)))
    else:
        k.make(o.size, o.fine, o.rays, o.out)
