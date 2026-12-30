#!/usr/bin/env python3
"""吊桥、栈道、梯子、栏杆，一件一个函数：ropeways.py zc_sling12 [--form 只看形] [--size 2048] [--fine 2] [--rays 18] [--out 文件夹]
头一组四件在这儿，后头的：吊桥在 ropeways_sling.py，栈道在 ropeways_gallery.py，梯子和栏杆在 ropeways_climb.py，
第二批（下坡的栈道、歇脚台、翻石棱、吊着的一段、接路的尾巴、废梯井、会塌的脆栈道）在 ropeways_more.py，
第三批（塌进水里的路沿、踢下来的梯子、浮桥、石头砸穿的一段）在 ropeways_third.py，都用这一条命令出。
尺寸跟路和桥、崖壁和水岸对好的：左右一格 4 米，走的面 y = 0，路的正中 z = 0，z 朝镜头。"""
from joinery import *

pi = np.pi


clip01 = lambda x: float(np.clip(x, .02, .98))


def fit(r, w, worn=True, ends=True):
    """一块老板上该有的东西：头上裂的口子、节疤、中间脚踩亮的、边上缺的"""
    L, ha = w.L, w.ha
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


def lace(k, decks, line, rc, out, piece, cord='扎', sides=5, tol=None, seed=1, mix=(.24, .22, .20, .10, .24), stop=()):
    """一根细绳沿着底绳一路扎过去，一块板一个扎法：over 斜着压过板面，left 从左边的缝上来、钻进板上的眼，right 从眼里上来、压过右边的沿，cross 来回压成个叉，under 从板底下走（面上看不见）。
    decks = 从左到右每块板 (左边 x, 右边 x, 那块板, 扎法或 None)；line(x) 是底绳正中；out = 外头朝哪边（1 朝镜头）；stop = 在哪几块后头断开"""
    r = np.random.default_rng(seed)
    q = k.cords[cord]['R']
    a, lo = rc + q, rc * .90 + q * .72                                   # lo = 从底下贴着走的时候，离正中多远（绳子是多边的，得多压进去一点）
    WAYS = ('over', 'left', 'right', 'cross', 'under')
    do = [d[3] or str(r.choice(WAYS, p=mix)) for d in decks]
    pre = [(r.uniform(.055, .085), r.uniform(-.045, .02), r.uniform(.36, .60)) for _ in decks]
    if out > 0: pre = [(j2, j1, f) if r.random() < .4 else (j1, j2, f) for j1, j2, f in pre]
    holes = []
    for (x0, x1, p, _), w, (j1, j2, f) in zip(decks, do, pre):           # 先把眼都钻好
        if w in ('left', 'right'):
            x, z = x0 + f * (x1 - x0), line((x0 + x1) / 2)[2] + out * a * 1.12
            t = (z - p.Oz) / p.Tz
            c = (x - p.Ox - p.Tx * t) / p.Ax
            p.hole(t, c, q * 1.35)
            holes.append((x, z))
        else:
            holes.append(None)

    def top(p, x, z):
        g, mid = line(x), p.at(clip01((z - p.Oz) / p.Tz / p.L) * p.L)[0]
        for f_ in (0, .08, .18, .32, .5, 1):                             # 正好落在缺口、板缝里：往板子当中挪一点再量
            y = p.reach([x + (mid - x) * f_, g[1] + .32, z], [0, -1, 0], .5)[0][1]
            if y > g[1] + rc + .012:
                break
        return np.array([x, y if y > g[1] + rc else g[1] + rc + .035, z])

    def press(p, x0, x1, za, zb):
        """压过板面的一道：两头让过板沿往下弯"""
        xs = np.array([x0 + .010, x0 + .3 * (x1 - x0), x0 + .7 * (x1 - x0), x1 - .010])
        return [top(p, x, z) + [0, q * .88, 0] for x, z in zip(xs, za + (zb - za) * np.array([0, .3, .7, 1]))]
    runs, now, whisk = [], [], []
    for j, ((x0, x1, p, _), w, (j1, j2, f), hole) in enumerate(zip(decks, do, pre, holes)):
        z = line((x0 + x1) / 2)[2]
        gl = (decks[j - 1][1] + x0) / 2 if j and x0 - decks[j - 1][1] < .12 else x0 - .035
        gr = (decks[j + 1][0] + x1) / 2 if j + 1 < len(decks) and decks[j + 1][0] - x1 < .12 else x1 + .035
        cl, cr = line(gl), line(gr)
        if not now:
            now += [cl + [0, a * .2, -out * a], cl + [-.004, -a, 0]]
        up = lambda e, c, s, zz: [[e + s * q * .55, (top(p, e - s * .014, zz)[1] + c[1]) / 2, c[2] + (zz - c[2]) * .8]]      # 贴着板沿上来
        if w in ('over', 'cross', 'left'):
            now += [cl + [.004, 0, out * a]] + up(x0, cl, -1, z + out * j1)
        if w == 'over':
            now += press(p, x0, x1, z + out * j1, z + out * j2) + up(x1, cr, 1, z + out * j2) + [cr + [-.004, 0, -out * a]]
        elif w == 'cross':
            now += press(p, x0, x1, z + out * j1, z + out * j2) + up(x1, cr, 1, z + out * j2) + [cr + [-.004, 0, -out * a], cr + [-.02, -lo, 0], (cl + cr) / 2 + [0, -lo, out * .01], cl + [.02, -lo, 0], cl + [.006, 0, -out * a]]
            now += up(x0, cl, -1, z + out * j2) + [v + [0, q * 1.1 * (0 < i < 3), 0] for i, v in enumerate(press(p, x0, x1, z + out * j2, z + out * j1))] + up(x1, cr, 1, z + out * j1) + [cr + [.004, 0, out * a]]
        elif w == 'left':
            hx, hz = hole
            now += [top(p, x0 + .010, z + out * j1) + [0, q * .88, 0], top(p, (x0 + .01 + hx) / 2 - .01, (z + out * j1 + hz) / 2) + [0, q * .95, 0]]
            now += [[hx - q * .5, top(p, hx - q * 2.2, hz)[1] + q * .55, hz], [hx, cl[1] + rc + .012, hz], [hx + .004, line(hx)[1], line(hx)[2] + out * a], line(hx + .03) + [0, -lo * .8, out * lo * .6]]
        elif w == 'right':
            hx, hz = hole
            now += [line(hx - .03) + [0, -lo * .8, out * lo * .6], [hx - .004, line(hx)[1], line(hx)[2] + out * a], [hx, cl[1] + rc + .012, hz], [hx + q * .5, top(p, hx + q * 2.2, hz)[1] + q * .55, hz]]
            now += [top(p, (x1 - .01 + hx) / 2 + .01, (z + out * j2 + hz) / 2) + [0, q * .95, 0], top(p, x1 - .010, z + out * j2) + [0, q * .88, 0]] + up(x1, cr, 1, z + out * j2) + [cr + [-.004, 0, -out * a]]
        else:                                                        # 贴着底绳靠外的下半边斜着走过去
            now += [line(x0 + u * (x1 - x0)) + lo * np.array([0, -np.sin(g), out * np.cos(g)]) for u, g in ((.25, 1.15), (.60, .75), (.9, 1.1))]
        now += [cr + [0, -lo, 0]]
        far = decks[j + 1][0] - x1 if j + 1 < len(decks) else 9
        if far > .12:                                                # 这儿掉了板：绳子空着绕过去，或者断了头
            if j in stop or far > 8:
                runs.append(now); now = []
            else:                                                     # 空着的绳扣一个一样：头尾各留一两个完整的，当中有一个拉长了垂下去，剩下的断成短须
                n = max(2, int(far / .105))
                at = (np.arange(n) + .5 + r.uniform(-.24, .24, n)) * far / n
                fate = ['ring'] * n
                if n > 3:
                    for i in range(1, n - 1): fate[i] = 'gone'
                    fate[int(r.integers(1, n - 1))] = 'long'
                    if n > 6: fate[int(r.integers(1, n - 1))] = 'ring'
                cut = False
                for i in range(n):
                    c = line(x1 + at[i])
                    if fate[i] == 'gone':
                        if not cut and now and r.random() < .55:      # 就在这儿断的：收住，甩一截出来
                            runs.append(now); now, cut = [], True
                        elif cut or r.random() < .6:                  # 断剩的一截：还缠着大半圈，头上支棱着
                            g = r.uniform(-.6, 1.2)
                            w = [c + [.012 * u_, a * np.cos(g + u_ * 1.5), out * a * np.sin(g + u_ * 1.5)] for u_ in range(4)]
                            w.append(w[-1] + [r.uniform(-.02, .03), -r.uniform(.02, .06), out * r.uniform(.0, .04)])
                            whisk.append(w)
                        continue
                    if not now:
                        now = [c + [-.03, -a * .3, -out * a]]
                    d = r.uniform(.17, .30) if fate[i] == 'long' else r.uniform(0, .02)
                    s_ = r.uniform(-.03, .03)
                    if fate[i] == 'long':
                        now += [c + [-.03, 0, -out * a * .9], c + [-.02, -d * .45, -out * a * .5], c + [s_, -d, out * .01], c + [.035 + s_ * .4, -d * .5, out * a * .8], c + [.02, 0, out * a], c + [.03, a, 0], c + [.045, 0, -out * a], c + [.05, -a, 0]]
                    else:
                        now += [c + [-.02 + s_ * .3, 0, out * a], c + [s_ * .5, a, 0], c + [.02, 0, -out * a], c + [.035, -a - d, 0]]
                if not now:
                    c = line(x1 + far - .04)
                    now = [c + [-.02, a * .2, -out * a], c + [-.01, -a, 0]]
    if now:
        runs.append(now)
    for p in runs:
        e = np.asarray(p[-1], float)
        path = smooth(np.array(p, float), .012)
        tail = dangle(e, [.3, -1, out * .5], r.uniform(.14, .34), n=7, seed=int(r.integers(1, 999)), wob=.06)
        k.rope(join(path, tail), cord, piece, sides=sides, tol=tol, far=.3)
        k.fray(tail[-1], tail[-1] - tail[-2], cord, piece, n=2, long=.08, scale=.75, seed=int(r.integers(1, 999)))
    for w in whisk:
        k.rope(smooth(np.array(w, float), .014), cord, piece, sides=max(sides - 1, 3), tol=tol, far=.3, taper=(1, .6))
    return do


def bent(p, r, much=.006, long=.5):
    """绷直的绳子也不是一条直线：每隔一截有一点弯"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(int(s[-1] / long), 2)
    off = r.normal(0, much, (n + 1, 3))
    off[0] = off[-1] = 0
    return p + np.stack([np.interp(s, np.linspace(0, s[-1], n + 1), off[:, i]) for i in range(3)], 1)


def pack(k, stones, piece, seed=1, faces=170, **kw):
    """桩脚边压的几块石头：(正中, 大小)，一块一个样，半截在土里"""
    r = np.random.default_rng(seed)
    for j, (at, size) in enumerate(stones):
        k.rock(at, size, (r.uniform(-60, 60), r.uniform(-12, 12), r.uniform(-14, 14)), piece, int(faces * (1.05 + 1.5 * size[0])), seed=200 + seed * 10 + j, tone=r.uniform(.80, 1.02), wane=r.uniform(.45, .95), **kw)


def chain(k, p, cord, piece, link=.165, wide=.092, seed=1, face=(1, 0, .6), n=11, tol=.0045, sides=5, skip=(), hang=None):
    """照 p 这条线挂一根铁链：一环横一环竖，环和环互相套着，每环歪一点。skip = 第几环不要（断口）；hang(这一环的正中) = 离拴着的地方多远，垂着的那截会晃。返回每一环的正中"""
    r = np.random.default_rng(seed)
    R = k.cords[cord]['R']
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    m = max(int(round(s[-1] / (link - 2 * R))), 1)
    step, out = s[-1] / m, []                                              # 匀着分，两头正好接上
    for i in range(m):
        t = (i + .5) * step
        c = np.array([np.interp(t, s, p[:, j]) for j in range(3)])
        d = unit(np.array([np.interp(min(t + .05, s[-1]), s, p[:, j]) - np.interp(max(t - .05, 0), s, p[:, j]) for j in range(3)]))
        u = np.asarray(face, float)
        u = unit(u - d * (u @ d))
        v = np.cross(d, u)
        a = (pi / 2 if i % 2 else 0) + r.normal(0, .14)
        w = u * np.cos(a) + v * np.sin(a)
        d2 = unit(d + w * r.normal(0, .05))
        out.append(c)
        if i in skip:
            continue
        l, b = link / 2 * r.uniform(.96, 1.03) - R, wide / 2 - R
        th = np.linspace(0, 2 * pi, n * 2 + 1)
        x, y = b * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .75, (l - b) * np.clip(np.sin(th) * 2.2, -1, 1) + b * np.sin(th)
        k.rope(c + w * x[:, None] + d2 * y[:, None], cord, piece, sides=sides, tol=tol, cap=(False, False), free=hang and max(float(hang(c)), 0.0))['luck'] = seed
    return np.array(out)


def plank_x(k, xa, xb, z, w, h, seed, piece='a', y=0.0, faces=330, dip=0.0, roll=0.0, **kw):
    """顺着走的长板：从 xa 到 xb，正中在 z，面在 y（两头可以不一样高：y = (左, 右)）"""
    r = np.random.default_rng(seed)
    y0, y1 = (y, y) if np.isscalar(y) else y
    q = dict(kind=BOARD, e0=AXED, x0=.02, e1=SAWN, wane=r.uniform(.012, .022), edge=r.uniform(.010, .016), cup=r.normal(.004, .004), bowb=dip, bowa=r.normal(0, .012), twist=r.normal(0, .03), tone=r.uniform(.78, 1.08), warm=r.uniform(0, .5), rot=r.choice([0, .15, .3]),
             pitha=r.uniform(-.08, .08), pithb=r.uniform(-.15, .0), soak0=r.uniform(.4, .9), soak0l=.16, soak1=r.uniform(.4, .9), soak1l=.16, seed=seed)
    q.update(kw)
    p = k.wood((xa, y0 - h / 2, z), (xb, y1 - h / 2, z + r.normal(0, .02)), (0, np.cos(roll), np.sin(roll)), w, h, piece, faces, (.42, 1, 1), **q)
    for _ in range(r.integers(1, 4)):
        p.split(90 + r.uniform(-60, 60), p.L - r.uniform(.2, .9), p.L + r.uniform(.1, .3), r.uniform(.005, .012), r.uniform(.03, .06), int(r.integers(1, 99)))
    p.split(90 + r.uniform(-60, 60), -.2, r.uniform(.2, .8), r.uniform(.005, .011), .05, int(r.integers(1, 99)))
    for _ in range(r.integers(1, 4)):
        p.knot(r.uniform(.1, .9) * p.L, 90 + r.uniform(-60, 60), r.uniform(.013, .024))
    return p


# ---------------- 吊桥 ----------------

def span_rig(k, piece, S, foot, rails, n, reach=1.2):
    """桥身的骨架：桥面底下一串，扶手绳一根一串。每个点只看自己在哪儿：离桥面多高，就跟扶手绳几成，所以吊绳两头都拴得住、哪儿也不裂。
    foot(x) = 桥面底下多高；rails = [(名字, 朝哪边（1 朝镜头）, 绳子的线 x → (x, y, z), 从 x 几到几, 几根骨头)…]"""
    deck = Chain('deck', [[x, foot(x), 0] for x in np.linspace(-S, S, n)], 1)
    hands, first = [], 1 + n
    for name, out, line, x0, x1, m in rails:
        hands.append((out, line, x0, x1, m, Chain(name, [[x, *line(x)[1:]] for x in np.linspace(x0, x1, m)], first)))
        first += m

    def skin(v):
        x, y, z = v.T
        low, f, J, W = foot(x), np.zeros(len(v)), *[np.zeros((len(v), 2)) for _ in range(2)]
        J = J.astype(int)
        for out, line, x0, x1, m, c in hands:
            on = (z * out > .05) & (x > x0 - .5) & (x < x1 + .5)
            g = np.clip((y - low - .08) / np.maximum(line(x)[1] - low - .08, .30), 0, 1)
            j, w = c.at((x - x0) / (x1 - x0) * (m - 1))
            f, J, W = np.where(on, g, f), np.where(on[:, None], j, J), np.where(on[:, None], w, W)
        a, b = deck.at((x + S) / (2 * S) * (n - 1))
        return blend((a, b, 1 - f), (J, W, f))
    k.rig(piece, deck.bones + [b for h in hands for b in h[5].bones], skin)


def hang_rig(k, piece, name, pts, flat=(), much=1.0):
    """从上头垂下来的一串：骨头排在 pts 上（从上往下），只看在多高。flat = [(y0, y1)…] 这几段里头当成一整块，不许拧。much = 跟着晃几成（吊着让人踩的板要小，剩下几成钉在根上不动）"""
    pts = np.asarray(pts, float)
    c = Chain(name, pts, 1)

    def skin(v):
        y = v[:, 1].copy()
        for a, b in flat:
            y = np.where((y < max(a, b)) & (y > min(a, b)), (a + b) / 2, y)
        J, W = c.at(np.interp(-y, -pts[:, 1], np.arange(len(pts))))
        return blend((J, W, np.full(len(v), much)), (np.zeros_like(J), np.tile([1.0, 0.0], (len(v), 1)), np.full(len(v), 1 - much))) if much < 1 else blend((J, W, np.ones(len(v))))
    k.rig(piece, c.bones, skin)


def sling12(k):
    """跨 12 坠 0.6。原点在桥正中、两头路面那么高。_a 左桥头，_b 桥身，_c 右桥头"""
    r = np.random.default_rng(1207)
    RC, RH, RV = .046, .029, .0215
    k.cord('底', RC); k.cord('扶', RH, old=.7); k.cord('吊', RV, old=.8); k.cord('扎', .0122)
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
            p = k.wood((c - yaw * lz, y + .042 - .3 * .8 * R, z0), (c + yaw * lz, y + .042 - .3 * .8 * R, z1), up, wd, .8 * wd, 'b', 210, (.36, 1, 1), kind=HALF, wane=.07, edge=.012, facet=.0015, **kw)
        else:
            p = k.wood((c - yaw * lz, y + h / 2, z0), (c + yaw * lz, y + h / 2, z1), up, wd, h, 'b', 120 if end != SNAPPED and event != 'bite' else 220, (.36, 1, 1), cup=r.normal(.003, .007), wane=r.uniform(.008, .022), edge=r.uniform(.008, .016), **kw)
        fit(r, p)
        if event == 'split': p.split(90 + 8, .35 * p.L, p.L + .5, .016, .075, 7)
        if event == 'bite': p.bite(20, p.L * .93, .16, .06, .06, 5)
        edge = wd / 2 * .96
        way = dict(split='cross', tilt='right', low='over').get(event)
        if event != 'half': front.append((c - edge, c + edge, p, way))
        back.append((c - edge, c + edge, p, 'over' if event == 'half' else None))
    # ---- 底绳
    xs = np.linspace(-6.0, 6.0, 121)
    posts = heads12(k, r)
    for out, name in ((1, 'front'), (-1, 'back')):
        mid = np.array([foot(out)(v) for v in xs]) + np.array([0, 1, 0]) * 0
        L, R_ = posts[name]
        l = L.loop(L.yt(-.02), RC, turns=2.6, start=pi / 2 - .6 * 2 * pi, pitch=RC * 2.02, n=34)[::-1]
        q = R_.loop(R_.yt(-.10), RC, turns=3.3, start=pi / 2, pitch=RC * 2.02, n=34)
        lead = smooth(np.array([l[0], (l[0] + mid[0]) / 2 + [0, -.015, 0], mid[0], mid[3]]), .03)
        tailr = smooth(np.array([mid[-4], mid[-1], (mid[-1] + q[0]) / 2 + [0, -.015, 0], q[0]]), .03)
        path = np.concatenate([l[::-1], lead[1:], mid[4:-4], tailr[:-1], q])
        k.rope(path, '底', 'b', sides=6, tol=.0095, far=.7)
        for e, d, s in ((l[-1], l[-1] - l[-2], 1), (q[-1], q[-1] - q[-2], 2)):       # 绳头搭下来，散了
            t = dangle(e, d, .42 if out > 0 else .25, n=8, stiff=.5, seed=s + 5 * (out > 0), wob=.03)
            pc = 'a' if s == 1 else 'c'
            k.rope(t, '底', pc, sides=6, tol=.004)
            k.fray(t[-1], t[-1] - t[-2], '吊', pc, n=4, long=.24, scale=.95, seed=s * 7 + out)
    lace(k, front, foot(1), RC, 1, 'b', sides=4, tol=.0085, seed=3)
    lace(k, back, foot(-1), RC, -1, 'b', sides=3, tol=.018, seed=4, mix=(.22, .20, .20, .0, .38))
    # 前头那根底绳绷断了一股：松开来，往下卷着
    for x0, way, n, sd in ((-2.62, 1, 6, 5), (-1.98, -1, 5, 6)):
        c = np.array([foot(1)(x0 + way * j * .055) + (RC + .004) * np.array([0, np.cos(2.2 + way * j * .75), np.sin(2.2 + way * j * .75)]) for j in range(n)])
        t = dangle(c[-1], c[-1] - c[-2] + [0, -.02, .03], .30 if way > 0 else .20, n=9, stiff=.18, seed=sd, wob=.10)
        k.rope(smooth(join(c, t), .015), '吊', 'b', sides=5, taper=(.7, .8), scale=.95, bend=6)
    # ---- 扶手绳：后头那根高，跟桥身一样往下坠；前头那根松了，垂得低
    hang = {}
    for out, name, mid_y, end_y, knots, lean in ((-1, 'back', top(0) + 1.02, .86, [-5.1, -3.95, -2.5, -1.35, .1, 1.35, 2.95, 4.05, 5.2], 0.0), (1, 'front', top(0) + .50, .66, [-4.55, -2.05, .75, 4.4], -.09)):
        L, R_ = posts[name]
        l = L.loop(L.yt(end_y + .01), RH, turns=4.4, start=pi / 2 - .4 * 2 * pi, pitch=RH * 2.02, n=34)[::-1]
        q = R_.loop(R_.yt(end_y - .03), RH, turns=3.7, start=pi / 2, pitch=RH * 2.02, n=34)
        line = lambda x: np.array([x, mid_y + (end_y - mid_y) * (x / 7.0 - lean * (1 - (x / 7.0) ** 2)) ** 2 + r.normal(0, .010), out * (.62 + .60 * abs(x / 7.0) ** 3)])
        keys = [l[0]] + [line(x) for x in knots] + [q[0]]                       # 吊绳把它往下拽出一个个小角，角和角之间绷着、微微坠
        spans = [sag(a, b, (.016 if out < 0 else .030) * np.linalg.norm(b - a) * r.uniform(.6, 1.5), n=16) for a, b in zip(keys[:-1], keys[1:])]
        mid = join(*spans)
        path = np.concatenate([l[::-1], mid[1:-1], q])
        k.rope(path, '扶', 'b', sides=5, tol=.0075, far=.6)
        for e, d, s in ((l[-1], l[-1] - l[-2], 1), (q[-1], q[-1] - q[-2], 2)):
            t = dangle(e, d, r.uniform(.3, .55), n=9, stiff=.22, seed=s + 11 * (out > 0), wob=.03)
            pc = 'a' if s == 1 else 'c'
            k.rope(t, '扶', pc, sides=5, tol=.004)
            k.fray(t[-1], t[-1] - t[-2], '扎', pc, n=3, long=.18, scale=.95, seed=s * 5 + out)
        hang[name] = lambda x, m=mid: np.array([x, np.interp(x, m[:, 0], m[:, 1]), np.interp(x, m[:, 0], m[:, 2])])
        for j, kx in enumerate(knots):
            a, b = hang[name](kx), foot(out)(kx + r.uniform(-.05, .05))
            broken = (name, j) in (('back', 6), ('front', 2))
            along = hang[name](kx + .05) - hang[name](kx - .05)
            up = hitch(a, along, RH, RV, tail=r.uniform(.05, .11), lean=r.uniform(-1, 1))      # 从吊绳那头进来，到短绳头
            if (name, j) == ('back', 2):                                  # 这根吊绳早没了，拿一截带杈的树枝顶着，两头拿细绳扎住
                z = -(RH + .030)
                g = k.wood(b + [.05, -.16, -.075], a + [-.03, .15, z], (0, 0, 1), .062, None, 'b', 240, (1, 1, 1), kind=ROUND, wane=.15, facet=.002, sa=.78, e0=AXED, x0=.03, e1=SNAPPED, x1=.05, bowa=.045, seed=62, tone=1.08, warm=.3)
                g.knot(.55, 100, .016).split(80, .2, .9, .006, .02, 3)
                k.wood(g.at(.78, 0, 0), g.at(.78, 0, 0) + [.20, .20, -.04], (0, 0, 1), .036, None, 'b', 110, (1, 1, 1), kind=ROUND, wane=.12, facet=.0015, sa=.7, e1=SNAPPED, x1=.03, seed=63, tone=1.0)
                for t_, sd in ((g.L - .15, 1), (.17, 2)):
                    o = a if sd == 1 else b
                    m, dz, ra = (g.at(t_) + o) / 2, abs(g.at(t_)[2] - o[2]) / 2, (RH if sd == 1 else RC) + .018
                    w_ = np.linspace(0, 2.6, 40) * 2 * pi
                    ring = np.stack([m[0] + np.linspace(-.035, .035, 40), m[1] + ra * np.sin(w_), m[2] + (dz + ra) * np.sign(np.cos(w_)) * np.abs(np.cos(w_)) ** .8], 1)
                    k.rope(join(smooth(ring[::2], .014), dangle(ring[-1], ring[-1] - ring[-2], .14, n=5, seed=sd + 60, wob=.06)), '扎', 'b', sides=4, tol=.004)
                continue
            if broken:                                                    # 断了：从扶手绳上耷拉下来一截
                t = dangle(up[0], [.1, -1, 0], .44 if out < 0 else .30, n=9, seed=30 + j, wob=.05)
                k.rope(join(t[::-1], up), '吊', 'b', sides=5 if out > 0 else 4, tol=.0060 if out > 0 else .0078, bend=6)
                k.fray(t[-1], t[-1] - t[-2], '扎', 'b', n=3, long=.15, scale=.78, seed=40 + j)
                continue
            dn = hitch(b, foot(out)(b[0] + .05) - foot(out)(b[0] - .05), RC, RV, down=False, tail=.05, lean=r.uniform(-1, 1))
            mid2 = (up[0] + dn[0]) / 2 + np.array([r.normal(0, .012), 0, .008])
            t = dangle(dn[-1], [r.uniform(-.4, .4), -1, .3], r.uniform(.04, .26), n=5, seed=50 + j, wob=.06)
            k.rope(join(up[::-1], smooth(np.array([up[0], mid2, dn[0]]), .04), dn, t), '吊', 'b', sides=5 if out > 0 else 4, tol=.0060 if out > 0 else .0078, bend=6)
    # ---- 耷拉着的那块板：前头一道绳扣还拴着它
    c = foot(1)(3.10)
    a, b = c + [.02, -.118, .035], c + [-.13, -1.308, .10]
    p = k.wood(a, b, (.30, 0, 1), .25, .052, 'b', 330, (1, 1, 1), e0=AXED, x0=.02, e1=SNAPPED, x1=.17, wane=.016, cup=.006, seed=61, soak1=.9, soak1l=.5, tone=.9, twist=.12)
    span_rig(k, 'b', S, lambda x: top(np.clip(x, -S, S)) - .055 - RC, [('railb', -1, hang['back'], -7.2, 7.2, 8), ('railf', 1, hang['front'], -7.2, 7.2, 8)], 11)
    p.split(85, .55, 1.6, .010, .05, 3).split(100, -.2, .35, .008, .05, 4).knot(.42, 100, .020).groove(.115, .03, .006).groove(.92, .024, .004, 90).stain(90, .13, .6, .02, .03)
    # 绳扣在板头上绕三道，左右各一股上去，绕住底绳：远看也得看得出是吊着的，不是飘着的
    Rk = .0122 * 1.3
    lp = p.loop(.115, Rk, turns=2.5, start=0.0, pitch=Rk * 2.05, n=16)
    if lp[0][0] < lp[-1][0]: lp = lp[::-1]                                # 头在右，尾在左
    for e, dx, sd in ((lp[0], .085, 1), (lp[-1], -.075, 2)):
        up = coil(c + [dx, 0, 0], [1 if dx > 0 else -1, 0, 0], RC + Rk, 1.6, Rk * 2.1, start=pi * .5, n=11)
        way = smooth(np.array([e, (e + up[0]) / 2 + [.006 * sd, 0, .016], up[0]]), .02)
        k.rope(join(lp[::-1], way, up) if sd == 1 else join(way, up), '扎', 'b', sides=5, scale=1.3)


def heads12(k, r):
    """两头的拴绳桩：四根都不一样，脚上拿石头挤住"""
    pack(k, [((-7.55, -.31, 1.32), (.96, .78, .74)), ((-6.55, -.40, 1.36), (.68, .54, .62)), ((-7.02, -.50, 1.66), (.44, .32, .32))], 'a', 1, 170)
    pack(k, [((-7.44, -.03, -1.18), (.52, .36, .40)), ((-6.66, -.07, -1.22), (.40, .28, .34))], 'a', 2, 100)
    pack(k, [((7.64, -.30, 1.32), (.80, .70, .66)), ((6.56, -.43, 1.40), (.60, .46, .58)), ((7.06, -.53, 1.62), (.36, .28, .30))], 'c', 6, 170)
    pack(k, [((7.52, -.05, -1.22), (.46, .38, .36)), ((6.70, -.06, -1.16), (.48, .28, .36))], 'c', 4, 100)
    lf = k.wood((-6.90, -.80, 1.27), (-7.30, 1.13, 1.32), (0, 0, 1), .30, None, 'a', 440, kind=ROUND, wane=.10, facet=.002, e1=ROTTEN, x1=.05, sa=.88, soak0=1, soak0l=.75, seed=71, tone=.92, bowa=.02)
    lf.split(75, .95, 2.1, .020, .10, 1).split(128, .35, 1.3, .010, .06, 2).split(30, .2, 1.0, .009, .05, 3).knot(1.18, 118, .026).groove(1.47, .09, .011).groove(.78, .13, .008)
    lb = k.wood((-7.00, -.70, -1.27), (-7.46, 1.27, -1.31), (0, 0, 1), .25, None, 'a', 340, kind=ROUND, wane=.09, facet=.002, e1=AXED, x1=.05, sa=.90, soak0=1, soak0l=.6, seed=72, tone=1.0, bowa=-.015)
    lb.split(95, 1.2, 2.3, .014, .08, 4).split(60, .4, 1.4, .009, .06, 5).knot(1.05, 70, .022).groove(1.58, .10, .009).groove(.72, .13, .008)
    rf = k.wood((6.93, -.80, 1.26), (7.42, 1.16, 1.34), (0, 0, 1), .235, .235, 'c', 420, kind=HEWN, edge=.022, wane=.05, facet=.004, e1=SNAPPED, x1=.10, soak0=1, soak0l=.7, seed=73, tone=.95)
    rf.split(80, .5, 1.95, .014, .08, 6).split(110, .1, .9, .009, .05, 7).mortise(1.62, .01, .055, .032).knot(1.12, 60, .020).groove(1.42, .09, .009).groove(.76, .15, .008)
    rb = k.wood((7.02, -.70, -1.27), (7.35, 1.36, -1.32), (0, 0, 1), .27, None, 'c', 340, kind=ROUND, wane=.12, facet=.002, e1=ROTTEN, x1=.07, sa=.80, soak0=1, soak0l=.6, seed=74, tone=1.05, bowa=.03)
    rb.split(70, .9, 2.2, .016, .09, 8).split(120, .3, 1.2, .009, .05, 9).knot(.95, 105, .024).groove(1.58, .09, .009).groove(.68, .15, .008)
    for p in (lf, lb, rf, rb):                                            # 走的面上多高 → 这根桩上的 t
        p.__dict__['yt'] = (lambda y, p=p: (y - p.Oy) / p.Ty)
    return dict(front=(lf, rf), back=(lb, rb))


# ---------------- 栈道 ----------------

WALL = -1.30                                                             # 后头崖壁面在 z 多少；梁伸进去到 -1.9


def socket(k, x, y, hw, hh, size, piece, seed, faces=460, **kw):
    """崖上凿的石眼：一圈鼓出来的石头，正中一个方孔。后头埋进崖里，崖面差个十几厘米也接得上"""
    q = k.rock((x, y, WALL - .13), size, (0, 0, kw.pop('roll', 0)), piece, faces, edge=.045, seed=seed, **dict(dict(wane=.55, relief=.0045, soak=.25, moss=.35, facet=.020, tone=.62), **kw))
    return q.mortise(size[0] / 2, 0, hw, hh, True, .15)


def gallery_strut(k):
    """栈道，4 米。原点在这一段正中、走的面上。两根梁从崖里伸出来：右边那根底下的斜撑是后来换的弯树枝；左边的撑早折了，上半截还吊在绳扣上，崖上只剩一个塞着断茬的石眼。
    前头的长木是两根接的，接头叠在一块儿捆着；板掉了两块，一块栽进窟窿里"""
    r = np.random.default_rng(402)
    k.cord('捆', .0235, old=.7); k.cord('扎', .0145)
    N, FR = 'a', (.42, 1, 1)
    # 梁：左边圆的，头往下沉了一点；右边砍方的，头烂了
    b1 = k.wood((-1.25, -.335, -1.95), (-1.13, -.372, 1.05), (0, 1, 0), .275, None, N, 700, FR, kind=ROUND, wane=.08, facet=.002, e1=SAWN, lb1=.14, la1=-.07, pitha=.016, pithb=-.012, soak1=.75, soak1l=.10, soak0=.9, soak0l=.7, tone=.95, seed=81)
    b1.split(200, 2.35, 3.5, .015, .11, 1).split(75, 2.0, 3.4, .010, .08, 2).split(320, 2.5, 3.3, .009, .07, 3).knot(2.3, 150, .026)
    b2 = k.wood((1.30, -.345, -1.95), (1.20, -.325, .90), (0, 1, 0), .245, .235, N, 700, FR, kind=HEWN, edge=.022, wane=.05, facet=.0045, e1=ROTTEN, x1=.06, pitha=-.03, pithb=.02, soak1=1, soak1l=.25, soak0=.9, soak0l=.7, rot=.35, tone=.88, seed=82)
    b2.split(260, 1.9, 3.3, .016, .11, 4).split(20, 2.1, 3.1, .009, .07, 5).bite(225, 2.76, .14, .06, .10, 3)
    # 右边的撑：一根天生带弯的树枝，皮剥了，还留着两个杈茬
    s2 = k.wood((1.50, -1.60, -1.90), (1.20, -.430, .46), (0, 0, 1), .20, None, N, 700, (1, 1, 1), kind=ROUND, wane=.13, facet=.002, e1=AXED, x1=.03, sa=.78, soak0=1, soak0l=.8, bowa=.085, bowb=.05, wava=.03, seed=84, tone=1.0)
    s2.split(95, .7, 2.0, .012, .06, 7).split(50, 1.6, 2.6, .008, .05, 8).knot(1.25, 60, .030).knot(1.75, 120, .022).groove(2.42, .06, .008)
    k.wood(s2.at(1.62, .045, .02), s2.at(1.62, .045, .02) + [.17, .13, .05], (0, 0, 1), .075, None, N, 150, (1, 1, 1), kind=ROUND, wane=.15, facet=.002, e1=SNAPPED, x1=.04, sa=.7, seed=88, tone=.95)
    # 左边的撑折了：上半截吊着，下半截的茬还塞在石眼里
    s1 = k.wood((-1.10, -.445, .56), (-1.33, -1.20, .47), (0, 0, 1), .185, None, N, 520, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=AXED, x0=.03, e1=SNAPPED, x1=.24, sa=.95, seed=83, tone=.95, soak1=.6, soak1l=.3)
    s1.split(75, .10, 1.1, .014, .08, 6).split(130, .35, 1.1, .009, .05, 2).knot(.42, 110, .022).groove(.17, .07, .009)
    k.wood((-1.44, -1.74, -1.90), (-1.39, -1.44, -1.02), (0, 0, 1), .185, None, N, 260, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, e1=SNAPPED, x1=.16, rot=.5, seed=89, tone=.75, soak=.7)
    # 石眼：右撑的脚、左撑的脚，还有一个是更早那条栈道留下的，空的
    socket(k, 1.42, -1.31, .130, .155, (.50, .52, .46), N, 91, roll=-4)
    socket(k, -1.42, -1.57, .130, .145, (.52, .46, .44), N, 92, roll=5)
    socket(k, .98, -.80, .090, .100, (.38, .34, .40), N, 93, roll=-7, tone=.55)
    # 长木：前头两根接的，叠着一截；后头一根
    l1 = k.wood((-2.16, -.142, .53), (.56, -.135, .50), (0, 1, 0), .170, None, N, 520, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=SNAPPED, x0=.12, e1=AXED, x1=.05, la1=.1, bowb=-.010, bowa=.02, sa=.86, seed=85, tone=1.02)
    l1.split(265, .5, 2.0, .011, .06, 9).split(285, 1.4, 2.6, .009, .05, 10).knot(1.35, 280, .022).groove(.98, .05, .006, 270)
    l1b = k.wood((-.34, -.128, .685), (2.12, -.140, .66), (0, 1, 0), .145, .150, N, 520, (1, 1, 1), kind=HEWN, edge=.016, wane=.07, facet=.004, e0=AXED, x0=.05, e1=SAWN, la0=.25, bowb=.008, seed=86, tone=.92)
    l1b.split(275, .3, 1.5, .009, .05, 11).knot(1.9, 285, .018).groove(1.56, .05, .006, 270)
    k.wood((-1.96, -.140, -.74), (2.08, -.135, -.72), (0, 1, 0), .155, None, N, 220, (.6, .8, .8), kind=ROUND, wane=.08, facet=.002, e0=SAWN, e1=AXED, x1=.03, seed=87, tone=.9)
    for t, s0 in ((2.16, .3), (2.52, 1.6)):                                # 接头捆了两道：绕着两根一起转
        c1, c2 = l1.at(t), l1b.at(t - 1.80)
        m, dz = (c1 + c2) / 2, abs(c2[2] - c1[2]) / 2
        a = s0 + np.linspace(0, 2.6, 44) * 2 * pi
        ring = np.stack([m[0] + np.linspace(-.04, .04, 44) + 0 * a, m[1] + .098 * np.sin(a), m[2] + (dz + .100) * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8], 1)
        e = dangle(ring[-1], ring[-1] - ring[-2], .16 if s0 < 1 else .30, n=6, seed=int(t * 10), wob=.06)
        k.rope(join(smooth(ring[::2], .014), e), '扎', N, sides=5)
    # 梁头上的木销：挡着长木不让它滚下去
    k.wood((-1.175, -.56, .80), (-1.150, -.035, .815), (0, 0, 1), .054, .048, N, 130, (1, 1, 1), kind=HEWN, edge=.008, wane=.04, facet=.003, e0=AXED, x0=.02, e1=ROTTEN, x1=.02, seed=90, tone=1.1)
    # 板：两米长，端头朝镜头，长长短短
    DECK = [(.27, 0, 'b', ''), (.33, .018, 'b', 'long'), (.19, .030, 'b', 'low'), (.28, .020, 'b', 'bite'), (.24, .026, 'h', ''), (.31, .022, 'b', 'snap'), (.23, .035, 'b', 'gone'), (.29, .025, 'b', 'drop'), (.21, .020, 'b', 'short'),
            (.33, .030, 'b', 'split'), (.18, .022, 'b', ''), (.26, .028, 'b', 'new'), (.30, .020, 'b', 'long'), (.22, .036, 'b', ''), (.25, .02, 'h', '')]
    fix = (3.97 - sum(w + g for w, g, *_ in DECK)) / (len(DECK) - 1)
    x = -1.985
    for i, (wd, gap, kind, ev) in enumerate(DECK):
        x += gap + (fix if i else 0)
        c, x = x + wd / 2, x + wd
        if ev == 'gone': continue
        h = r.uniform(.045, .070) if ev != 'low' else .036
        z1 = .84 + r.normal(0, .045) + dict(long=.17, short=-.10).get(ev, 0)
        z0 = -1.22 + r.uniform(0, .05)
        end, ex = (SAWN, 0) if r.random() < .5 else (AXED, .025)
        if ev == 'snap': end, ex, z1 = SNAPPED, .20, .50
        yaw, roll = r.normal(0, .024), r.normal(0, .018)
        kw = dict(e0=SAWN, e1=end, x1=ex, la1=r.normal(0, .08), lb1=r.normal(0, .10), twist=r.normal(0, .035), bowb=r.normal(-.004, .006), bowa=r.normal(0, .010), tone=r.uniform(.72, 1.10) if ev != 'new' else 1.35, warm=r.uniform(0, .5),
                  soak1=r.uniform(.5, .95) if ev != 'new' else .2, soak1l=r.uniform(.08, .28), soak0=.9, soak0l=.5, rot=r.choice([0, .1, .3]), seed=100 + i, pitha=r.uniform(-.07, .07), pithb=r.uniform(-.13, .03))
        if ev == 'drop':                                                  # 栽下去的那块：后头还搭在长木上，前头从窟窿里掉下去，斜着露在底下
            kw.update(e1=SNAPPED, x1=.15)
            p = k.wood((c + .02, -.030, -.98), (c - .10, -.93, .33), (0, .8, .6), wd, h, N, 420, (.6, 1, 1), cup=.006, wane=.016, edge=.012, **kw)
            p.split(84, .6, p.L + .4, .013, .06, 7).split(110, -.2, .5, .008, .05, 3).knot(.95, 80, .022).nail(90, .30, -.05, .012, .010).stain(90, .30, .62, -.05, .02, .9)
            continue
        up = (-np.sin(roll), np.cos(roll), 0)
        if kind == 'h':
            R = wd / 2
            y = -.055 + .042 - .24 * R
            p = k.wood((c - yaw, y, z0), (c + yaw, y, z1), up, wd, .8 * wd, N, 280, (.36, 1, 1), kind=HALF, wane=.07, edge=.012, facet=.0015, **kw)
            for z in (.52, .675, -.73):
                p.house(270, z - z0, .080, .055)
        else:
            y = -.055 + h / 2
            p = k.wood((c - yaw, y, z0), (c + yaw, y, z1), up, wd, h, N, 200 if end != SNAPPED else 360, (.36, 1, 1), cup=r.normal(.003, .006), wane=r.uniform(.008, .020), edge=r.uniform(.008, .016) if ev != 'new' else .006, **kw)
        t = (.52 if c < .1 else .67) - z0
        for _ in range(r.integers(1, 4)):
            p.split(90 + r.uniform(-70, 70), p.L - r.uniform(.15, .7), p.L + r.uniform(.1, .3), r.uniform(.005, .013), r.uniform(.03, .06), int(r.integers(1, 99)))
        if r.random() < .6: p.knot(r.uniform(.5, .92) * p.L, 90 + r.uniform(-50, 50), r.uniform(.012, .022))
        p.shine(90, p.L * .52, .45, r.uniform(.7, 1.0), wd * r.uniform(.4, .7))
        if ev != 'snap':
            for a in (-.27, .27):
                p.nail(90, t + r.normal(0, .012), a * wd + r.normal(0, .008), .012, .004)
                p.stain(90, t, t + r.uniform(.10, .24), a * wd, .016, .8)
        if ev == 'split': p.split(84, .9, p.L + .6, .022, .08, 7)
        if ev == 'bite': p.bite(160, p.L - .10, .16, .07, .06, 5)
    # 栏杆：左边一根歪着的桩，绳子从上头垂下来，搭过板边，断头挂在外头；右边那根齐着板断了
    p1 = k.wood((-1.66, -.40, .67), (-1.86, 1.02, .83), (0, 0, 1), .155, None, N, 560, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, e0=AXED, x0=.03, e1=ROTTEN, x1=.05, sa=.84, seed=121, tone=.92, bowa=.035, soak0=.8, soak0l=.3)
    p1.split(100, .7, 1.7, .013, .06, 2).split(60, .1, .8, .008, .05, 3).knot(.85, 60, .022).groove(1.18, .07, .009).groove(.27, .035, .006)
    p2 = k.wood((1.62, -.38, .81), (1.66, .24, .84), (0, 0, 1), .14, None, N, 340, (1, 1, 1), kind=ROUND, wane=.10, facet=.002, e0=AXED, x0=.02, e1=SNAPPED, x1=.17, seed=120, tone=.98, soak0=.8, soak0l=.3)
    p2.split(70, .1, .8, .011, .05, 1).groove(.25, .035, .006)
    for p, l, s0, t0 in ((p1, l1, .3, .27), (p2, l1b, 1.2, .25)):          # 桩脚绑在前头那根长木上
        q = p.loop(t0, .0145, turns=2.4, start=s0, pitch=.029, n=12)
        e = l.loop(float((p.at(t0)[0] - l.Ox) / l.Tx), .0145, turns=2.2, start=pi * .9, pitch=.030, n=12)
        k.rope(q, '扎', N, sides=5)
        k.rope(e, '扎', N, sides=5)
    q = knot(p1, 1.14, .0235, 3.3, .048, start=pi * .9, n=18)
    d = q[-1]
    path = smooth(np.array([d, d + [.07, -.16, .05], [-1.56, .42, .87], [-1.38, .13, .90], [-1.18, .045, .93], [-1.02, .036, .985], [-.955, -.06, 1.045], [-.94, -.28, 1.05], [-.95, -.52, 1.04]]), .02)
    k.rope(join(q, path), '捆', N, sides=6)
    k.fray(path[-1], path[-1] - path[-2], '扎', N, n=3, long=.17, scale=.8, seed=9)
    # 撑和梁交着的地方捆了几道
    q = b2.loop(2.32, .0235, turns=3.2, start=pi * .8, pitch=.049, n=28)
    t = dangle(q[-1], [.2, -1, .2], .50, n=8, seed=22, wob=.05)
    k.rope(join(q, t), '捆', N, sides=6)
    k.fray(t[-1], t[-1] - t[-2], '扎', N, n=3, long=.14, scale=.8, seed=32)
    k.rope(s2.loop(2.36, .0235, turns=2.2, start=.5, pitch=.048, n=28), '捆', N, sides=6)
    q = b1.loop(2.36, .0235, turns=2.3, start=pi * .5, pitch=.050, n=28)
    e = s1.loop(.15, .0235, turns=2.3, start=pi * .9, pitch=.048, n=28)
    k.rope(join(q, smooth(np.array([q[-1], (q[-1] + e[0]) / 2 + [.02, 0, .03], e[0]]), .02), e), '捆', N, sides=6)


# ---------------- 梯子 ----------------

def ladder_log(k):
    """独木梯：一根粗树干斜靠在石台边上，朝右上的那一面砍出八级脚窝，砍进去三分之一，踩的面是平的，从侧面数得清；深浅高矮不一样，有两级的唇踩塌了。第五级的唇劈掉了，敲进去一根短橛子，拿绳勒住；
    头上是个天生的杈，一枝断了，一枝搭过台沿；再拿一根绳拴在台上的石头上。脚上带着一截根，石头挤着。
    原点在梯脚旁边的地面上，往左上靠（天光从右后上方来，正好打在脚窝上；要往右爬就转半圈），爬 3.0 米：台沿在 x = -0.72，台面 y = 3.0。
    下头是照着往右靠写的，最后一句才转过去"""
    k.cord('捆', .0215, old=.8); k.cord('扎', .0140)
    k.both = True
    a, b = np.array([-.62, -.16, .03]), np.array([.70, 3.26, -.05])
    T = unit(b - a)
    t = k.wood(a, b, (-1, .35, 0), .385, None, 'a', 2700, (1, 1, 1), kind=ROUND, sa=.58, wane=.11, facet=.0025, flare=.30, e0=ROTTEN, x0=.03, e1=SNAPPED, x1=.24, bowb=.050, bowa=.02, wava=.022, twist=.10, soak0=1, soak0l=.62, tone=1.0, seed=140, pitha=.01, pithb=-.02)
    lean = T[0] / T[1]                                                     # 梯子斜着，踩的面还是平的：往外走一米，顺着树干退下去这么多
    H = [(.34, 92, .124, .20), (.70, 79, .108, .30), (1.03, 97, .136, .21), (1.43, 85, .116, .31), (1.76, 94, .074, .30), (2.07, 82, .106, .19), (2.44, 96, .088, .27), (2.74, 87, .098, .17)]
    for i, (h, ang, deep, rise) in enumerate(H):
        at = (h - a[1]) / T[1]
        t.chop(ang, at, deep, rise, lean * (.92 + (.10, -.06, .02, .12, 0, -.05, .08, 0)[i]) if i != 4 else 1.15)
        t.shine(ang, at - .02, .07, .8, .09)
    for i, x, dp, sd in ((1, .10, .045, 3), (3, -.12, .060, 8), (6, .06, .040, 5)):   # 踩塌了的唇：靠一边缺一口
        h, ang, deep, rise = H[i]
        t.bite(ang + (38 if x > 0 else -38), (h - a[1]) / T[1] - .015, .055, dp, .075, sd)
    for i in (0, 2, 3, 6):                                                 # 踩凹下去的
        t.groove((H[i][0] - a[1]) / T[1] - .004, .030, .012, H[i][1])
    y5 = (1.76 - a[1]) / T[1]
    t.bite(70, y5 - .03, .13, .075, .11, 7)
    t.split(186, .35, 1.75, .014, .10, 2).split(172, 1.45, 3.1, .012, .09, 9).split(10, .5, 1.6, .012, .07, 5).split(356, 1.35, 2.6, .010, .07, 8).split(6, 2.5, 3.9, .013, .09, 3).split(200, -.2, .42, .011, .07, 4).split(160, 1.9, 2.8, .007, .05, 6).knot(1.30, 5, .026).knot(2.45, 172, .022).knot(.62, 178, .019)
    # 天生的杈：一枝往右搭过台沿，一枝早断了，只剩主干头上那一把茬
    n = t.at(3.12)
    f = k.wood(n + [-.03, -.05, .0], n + [.58, .56, -.16], (0, 0, 1), .185, None, 'a', 520, (1, 1, 1), kind=ROUND, sa=.60, wane=.13, facet=.002, e0=SAWN, e1=AXED, x1=.06, bowb=.05, seed=141, tone=1.0)
    f.split(80, .3, .9, .010, .05, 5).knot(.42, 100, .016)
    # 第五级：敲进去一根短橛子当脚踏，朝左平着伸出来，拿绳从树干上勒了几道
    c = t.at(y5 + .02, 0, t.hb * .35)
    p = k.wood(c, c + [-.305, .028, .045], (0, 1, 0), .076, None, 'a', 240, (1, 1, 1), kind=ROUND, wane=.12, facet=.002, sa=.86, e0=SAWN, e1=AXED, x1=.03, bowb=-.010, seed=146, tone=1.12, warm=.4)
    p.shine(90, .19, .07, .9, .06).split(30, .15, .5, .006, .02, 2)
    # 绳从树干上绕过来，压着橛子根，再绕回去：两道斜的一道平的
    q = .0140
    for (t0, dt), st, turns, sd in (((y5 - .045, .11), .02, 2.6, 3), ((y5 + .075, -.12), .45, 1.7, 4)):
        g = t.loop(t0, q, turns=turns, start=st * 2 * pi, pitch=dt / turns, n=34)
        d = np.linalg.norm(np.cross(g - np.array([p.Ox, p.Oy, p.Oz]), np.array([p.Tx, p.Ty, p.Tz])), axis=1)
        s_ = (g - np.array([p.Ox, p.Oy, p.Oz])) @ np.array([p.Tx, p.Ty, p.Tz])
        near = (d < .038 + q) & (s_ > .02)
        out = unit(np.stack([g[:, 0] * 0, np.sign(g[:, 1] - np.interp(g[:, 0], [p.at(p.L)[0], p.Ox], [p.at(p.L)[1], p.Oy])), g[:, 0] * 0], 1) + 1e-6)
        g = g + out * (np.where(near, .038 + q - d, 0))[:, None]
        k.rope(join(smooth(g[::2], .015), dangle(g[-1], g[-1] - g[-2], .12 + .16 * (sd - 3), n=6, seed=sd, wob=.06)), '扎', 'a', sides=5)
    # 根：从根颈上斜着扎进地里，左边那条粗
    for (x0, y0, z0), (x1, y1, z1), w0, bw, sd in (((-.60, .16, .10), (-1.02, -.20, .24), .175, .05, 142), ((-.56, .14, .16), (-.42, -.20, .46), .15, .045, 143), ((-.58, .10, -.08), (-.80, -.20, -.32), .13, .03, 145)):
        k.wood((x0, y0, z0), (x1, y1, z1), (0, 1, 0), w0, None, 'a', 220, (1, 1, 1), kind=ROUND, sa=.50, wane=.17, facet=.002, e0=ROTTEN, x0=.02, e1=SAWN, bowb=bw, soak=.75, seed=sd, tone=.82)
    pack(k, [((-.92, .05, .30), (.50, .34, .36)), ((-.24, .03, .28), (.38, .26, .30)), ((-1.18, -.02, .02), (.32, .22, .28))], 'a', 7)
    # 顶上的拴绳：在杈底下绕几圈，往右拉到台面上，拴住一块石头；余下一截从梯子上搭下来
    r0 = k.rock((1.72, 3.09, -.42), (.46, .34, .40), (18, 0, 6), 'a', 190, seed=235, tone=.95, wane=.6, soak=.2, moss=.6)
    g = t.loop(3.00, .0215, turns=3.3, start=pi * 1.5, pitch=.045, n=34)
    h = r0.loop(.20, .0215, turns=-1.32, start=pi * .75, pitch=.05, n=34)      # 从石头背后翻上来，绕一圈，再翻到前头
    e0 = dangle(g[0], g[0] - g[1] + [.02, -.02, .02], .95, n=14, stiff=.16, seed=5, wob=.05)
    lay = smooth(np.array([g[-1], (g[-1] + [.86, 3.030, -.06]) / 2 + [0, .035, 0], [.86, 3.030, -.06], [1.18, 3.024, -.02], [1.40, 3.034, -.12], [1.57, 3.150, -.185], h[0]]), .03)
    x, y, z = h[-1]                                                        # 余下的一截从石头前头耷拉下来，散开的头正好搭到台面上
    e1 = smooth(np.array([h[-1], [x + .008, y - .040, z - .016], [x + .024, y - .080, z - .028], [x + .034, y - .112, z - .034]]), .02)
    k.rope(join(e0[::-1], g, lay[1:-1], h, e1), '捆', 'a', sides=6)
    k.fray(e0[-1], e0[-1] - e0[-2], '扎', 'a', n=3, long=.17, scale=.85, seed=6)
    k.fray(e1[-1], e1[-1] - e1[-2], '扎', 'a', n=3, long=.16, spread=.32, scale=.78, seed=9, floor=3.0)
    k.turn(180)


# ---------------- 栏杆 ----------------

def fence_rope(k):
    """三根高矮不一的歪木桩，一根绳搭过去，中间断了一截拖在地上。4 米，原点在正中地面上"""
    k.cord('粗', .0225, old=.7, dirt=.6); k.cord('扎', .0140)
    p1 = k.wood((-1.66, -.35, .02), (-1.94, 1.24, .12), (0, 0, 1), .175, None, 'a', 620, (1, 1, 1), kind=ROUND, wane=.11, facet=.0025, e1=AXED, x1=.07, la1=.25, sa=.86, bowa=.03, soak0=1, soak0l=.75, seed=160, tone=1.0)
    p1.split(82, .55, 1.7, .013, .07, 1).split(120, .2, .95, .009, .05, 2).split(30, .8, 1.6, .008, .05, 3).knot(.78, 62, .021).knot(1.22, 118, .016).groove(1.14, .11, .010).groove(.60, .03, .006)
    p2 = k.wood((.06, -.35, -.02), (.20, .76, .03), (0, 0, 1), .195, None, 'a', 620, (1, 1, 1), kind=ROUND, wane=.12, facet=.0025, e1=ROTTEN, x1=.06, sa=.92, bowa=-.02, rot=.35, soak0=1, soak0l=.7, soak1=.8, soak1l=.15, seed=161, tone=.88)
    p2.split(95, .35, 1.4, .020, .10, 4).split(40, .5, 1.3, .010, .06, 5).knot(.62, 130, .020).groove(.90, .07, .012)
    p3 = k.wood((1.60, -.35, -.03), (1.97, .97, .10), (0, 0, 1), .155, .150, 'a', 620, (1, 1, 1), kind=HEWN, edge=.016, wane=.06, facet=.0045, e1=SNAPPED, x1=.11, soak0=1, soak0l=.75, seed=162, tone=1.05)
    p3.split(100, .4, 1.5, .012, .06, 6).split(55, .9, 1.7, .009, .05, 7).knot(.70, 80, .018).groove(1.00, .10, .010)
    pack(k, [((-1.49, .02, .15), (.40, .26, .30)), ((-1.89, .02, .13), (.28, .20, .24)), ((-1.70, -.03, .24), (.24, .16, .20))], 'a', 11)
    pack(k, [((-.10, .03, .12), (.34, .28, .28)), ((.27, -.01, .10), (.28, .18, .24)), ((.06, -.02, -.17), (.32, .18, .24))], 'a', 15)
    pack(k, [((1.86, .02, .10), (.36, .22, .30)), ((1.53, -.01, -.13), (.30, .20, .24)), ((1.58, -.03, .16), (.22, .15, .18))], 'a', 13)
    # 左边一段：从左桩绷到中间那根，绕一圈，断头搭下来拖在地上
    a = p1.loop(1.14, .0225, turns=3.6, start=pi / 2 - .6 * 2 * pi, pitch=.047, n=34)
    b = p2.loop(.90, .0225, turns=2.5, start=pi / 2, pitch=.049, n=34)
    d = b[-1]
    k.rope(np.concatenate([a, sag(a[-1], b[0], .19, 30, -.05)[1:-1], b, smooth(np.array([d, d + [.10, -.16, .16], d + [.17, -.42, .21], [d[0] + .23, .10, d[2] + .20], [d[0] + .33, .023, d[2] + .22], [d[0] + .52, .0225, d[2] + .30]]), .02)[1:]]), '粗', 'a', sides=7, swing=[(a[-1], b[0], .42)])
    e = np.array([d[0] + .52, .023, d[2] + .30])
    k.fray(e, [1, 0, .35], '扎', 'a', n=4, long=.26, scale=1.05, seed=3, floor=0)
    t = dangle(a[0], a[0] - a[1], .42, n=9, stiff=.22, seed=4, wob=.03)
    k.rope(t, '粗', 'a', sides=7, cap=(False, True))
    k.fray(t[-1], t[-1] - t[-2], '扎', 'a', n=4, long=.20, scale=1.0, seed=5)
    # 右边一段：还拴在右桩上，顺着桩滑下来，在地上弯了两弯
    c = p3.loop(1.00, .0225, turns=3.4, start=pi / 2 - .4 * 2 * pi, pitch=.047, n=34)[::-1]
    g = c[0]
    path = smooth(np.array([g, g + [-.13, -.10, .05], g + [-.25, -.36, .10], [g[0] - .33, .13, .20], [g[0] - .44, .023, .24], [g[0] - .62, .023, .33], [g[0] - .80, .023, .27], [g[0] - .90, .023, .10], [g[0] - 1.02, .023, .05], [1.02 - .38, .023, .12]]), .02)
    k.rope(np.concatenate([c[::-1], path[1:]]), '粗', 'a', sides=7)
    k.fray(path[-1], path[-1] - path[-2], '扎', 'a', n=4, long=.26, scale=1.05, seed=7, floor=0)


SETS = {'zc_sling12': sling12, 'zc_gallery_strut': gallery_strut, 'zc_ladder_log': ladder_log, 'zc_fence_rope': fence_rope}


def main():
    a = argparse.ArgumentParser()
    a.add_argument('name'); a.add_argument('--form', action='store_true'); a.add_argument('--size', type=int, default=2048); a.add_argument('--fine', type=int, default=2)
    a.add_argument('--rays', type=int, default=18); a.add_argument('--out'); a.add_argument('--view', default='0,0.1,0,15'); a.add_argument('--turns', default='0'); a.add_argument('--png'); a.add_argument('--px', default='1500x700'); a.add_argument('--tilt', type=float, default=.055)
    o = a.parse_args()
    k = Kit(o.name)
    SETS[o.name](k)
    if o.form:
        k.gather(h=.02)
        x, y, z, v = map(float, o.view.split(','))
        k.look(o.png or '/tmp/%s_form.png' % o.name, (x, y, z), v, [float(t) for t in o.turns.split(',')], tuple(map(int, o.px.split('x'))), o.tilt)
        print('木料 %d 绳子 %d' % (len(k.woods), len(k.ropes)))
    else:
        k.make(o.size, o.fine, o.rays, o.out)


if __name__ == '__main__':                                                # 别的几批挂在同一份 SETS 上，所以把自己当模块再请进来
    import ropeways
    import ropeways_sling, ropeways_gallery, ropeways_climb, ropeways_more, ropeways_third
    ropeways.main()
