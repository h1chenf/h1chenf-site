"""图五：白岸。一整片像缎子一样淌下来的白蜡，流进灰白的浅海；左边是蜡山，海里立着两根白石柱。隐藏 BOSS 在这儿打。
横着两屏多（主角走 X 3.6 到 33.4）。他图上那一屏是镜头停在最左边的样子；越往右水越靠近，人站的只剩一条白岸，身后是灰镜子一样的水，黑主角、白 BOSS 都衬得出来。

地面和裂地一个做法，照镜头看过去一行行铺（relief.view）；花纹是用户图上那片蜡地，往右照着它接长（wax）。
左边三层蜡山、两根白石柱和水上那团亮雾，直接取他图上的画面，按量出来的远近立起来（hills、mist）。
用法：shore.py [蜡 描 近左 近右 中 山 雾]        先「蜡」后「近左 近右 中」；QUICK=2 贴图缩一半。"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ni

import kit as k
import plan as p
import relief as r
from kit import ss

Q = int(os.environ.get('QUICK', 1))
CAM = p.CAM['岸']
GLOW = 64                                   # 天边那团光在右前方
PART = dict(近左=(-14., 18., 794., 592., 4096, 640, .02), 近右=(18., 50., 794., 592., 4096, 640, .02), 中=(-26., 50., 596., 512., 4096, 300, .035))


EDGE = np.array([(-40, 40), (-19, 35), (-3.8, 22.6), (1, 22), (2.7, 18.4), (6.3, 15.1), (8.3, 12.2), (9.6, 8.6), (11.2, 5.4), (13.5, 4.0), (60, 4.0)])          # 水边：(X, Y)，X 9.6 以前是图上量的


def shore(X):
    """水边在哪儿（Y）：左边离人远，往右慢慢靠过来，到 X=13 以后只隔三四米。"""
    n = lambda f, sd: k.noise1w(X * f + 40, sd)
    y = np.interp(X, *EDGE.T)
    return y + ss(9., 15., X) * (.9 * n(.10, 1) + .35 * n(.33, 2))


def ground(X, Y):
    """地有多高：大起伏很缓，花纹全在图里；人走的那条线是平的；到水边慢慢沉下去。"""
    n = lambda f, sd, o=3: k.fbm(np.stack([X * f, Y * f, 0 * X], -1), sd, o)
    path = .25 + .75 * ss(.5, 2.4, np.abs(Y))
    d = shore(X) - Y                                                               # 离水边多远，正的在岸上
    h = (.16 * n(.10, 6) + .07 * n(.33, 7)) * path * (.2 + .8 * ss(-.5, 6., d)) + .02
    h = h - .50 * ss(2.4, -3.0, d) - .9 * ss(-3, -14, d)
    h = h - .10 * ss(-.6, -2.4, X + .25 * (Y + 2.8)) * ss(.4, -1.2, Y) - .5 * ss(-4.5, -8, X) * ss(5, 9, Y)       # 左边让给蜡山
    return h.astype(np.float32)


def veins(X, Y):
    """蜡皱起来的一道道细棱：只用来算「大样」，告诉补图的往哪儿走。返回 高度、棱。"""
    n = lambda f, sd, o=4: k.fbm(np.stack([X * f, Y * f, 0 * X], -1), sd, o)
    a = np.radians(-37)
    u, v = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)          # u 顺着褶子淌，v 横着过褶子
    v = v + 1.9 * n(.055, 1, 3) + .55 * n(.22, 2, 3)
    q = lambda fu, fv, sd, o=2: 1 - np.abs(np.clip(k.fbm(np.stack([u * fu, v * fv, 0 * u + sd], -1), sd, o) * 1.7, -1, 1))
    c1, c2, c3 = q(.055, .30, 3) ** 3.2, q(.10, .75, 4) ** 3.6, q(.22, 2.1, 5) ** 4
    h = .62 * c1 + .22 * c2 + .055 * c3 + .15 * n(.09, 6, 3)
    return h.astype(np.float32), np.clip(c1 ** 2.2 + .6 * c2 ** 2.2 + .35 * c3 ** 2, 0, 1.5).astype(np.float32)


# ---- 蜡地的图 ----
# 他图上露出来的那片地原样留下（KEEP，图上的像素）；往右接长的两屏、被山挡住的地方，照着它补，顺着 veins 的大样走。
KEEP = [(470, 588), (512, 572), (560, 531), (700, 532), (760, 543), (900, 553), (1000, 566), (1080, 584), (1100, 640), (1215, 652), (1290, 662), (1343, 672), (1343, 767), (585, 767), (577, 748), (550, 716), (526, 688), (500, 661), (472, 634), (458, 614)]
SHALLOW = [(330, 574), (400, 562), (470, 548), (520, 534), (560, 523), (640, 518), (760, 523), (900, 538), (1000, 553), (1060, 570), (1000, 585), (760, 565), (560, 560), (512, 592), (470, 608), (436, 604), (405, 594), (372, 588), (345, 583)]          # 岸边浅水那一条，还有褶山脚下，也看得见
WEIGHT, GUIDE, PATCH, LINE, SOFT = .5, (1.5, 3), 3, .20, .10
PX, X0, X1, TOP, BOT = 80, -26., 50., 500, 796          # 一米几个点、从哪儿到哪儿、画面上哪几行


def lay():
    """地铺平以后每个点在哪儿（X、Y），对着他图上哪一点（x、row）；at(图, 几阶) 从他那个镜头的图上取。"""
    c = CAM
    X, row = np.meshgrid(X0 + (np.arange(int((X1 - X0) * PX)) + .5) / PX, np.arange(TOP, BOT) + .5)
    d = c.f * c.hc / (row - c.yh)
    x = 672 + c.f * X / d
    at = lambda q, o: np.stack([ni.map_coordinates(q[..., i], [np.minimum(row, 767) - .5, np.clip(x, 0, 1343) - .5], order=o, mode='nearest') for i in range(q.shape[-1])], -1).astype(np.float32)
    return X, d - c.D, x, row, at


def photo():
    return np.asarray(Image.open(f'{p.W}/ref_岸.png').convert('RGB'), np.float32) / 255


def wax():
    """整条地铺平成一张长图：横着是 X，竖着是画面上第几行。"""
    from fill import fill
    c, a = CAM, photo()
    X, Y, x, row, at = lay()
    kept = (at(poly(KEEP, .1, 1)[..., None], 1)[..., 0] > .5) & (row < 767) & (x > 0) & (x < 1343)
    b = at(a, 3)
    want = (Y < shore(X) + 3.2) & (row > 552) & (X > -10.5)
    hole = want & ~kept
    # 大样：照天光算一遍 veins，去掉大块的明暗，分布调到和他图上一样
    h, r1, r0 = 25, 520., 800.
    dy = .03
    yy = np.arange(c.f * (c.hc - .7) / (r1 - c.yh) * 0 + c.f * (c.hc - .7) / (r0 - c.yh) - c.D, 24., dy)
    xx = X0 + (np.arange(int((X1 - X0) * h)) + .5) / h
    gx, gy = np.meshgrid(xx, yy)
    z, rim = veins(gx, gy)
    sy, sx = np.gradient(z, dy, axis=0), np.gradient(z, 1 / h, axis=1)
    g = np.radians(GLOW)
    lit = .5 + .5 * np.tanh(-1.5 * (sy * np.sin(g) + sx * np.cos(g))) + 1.1 * rim
    J = r.view(z * .3, c, yy[0] + c.D, dy, BOT - .5, -1., BOT - TOP)
    look = lambda v: ni.zoom(r.pick(v, np.where(J < 0, len(yy) - 2, J))[::-1], (1, X.shape[1] / v.shape[1]), order=1, grid_mode=True, mode='nearest')
    lit, rim = look(lit), look(rim)
    flat = lambda v: ni.gaussian_filter(v, GUIDE) - ni.gaussian_filter(v, (22, 60))
    his = b @ np.array([.3, .59, .11], np.float32)
    his = flat(np.where(kept, his, ni.gaussian_filter(np.where(kept, his, 0), 30) / np.maximum(ni.gaussian_filter(kept.astype(np.float32), 30), 1e-3)))
    mine = flat(lit)
    q = np.linspace(0, 100, 200)
    mine = np.interp(mine, np.percentile(mine[hole], q), np.percentile(his[ni.binary_erosion(kept, iterations=8)], q))
    guide = np.where(kept, his, mine)
    span = np.where(np.arange(TOP, BOT) > 762, 44, 12)
    base = b[kept].mean(0)[None, None] * np.ones_like(b)
    o = fill(b, hole, kept, guide, WEIGHT, span, PATCH, first=(base + guide[..., None]).astype(np.float32))
    np.savez(f'{p.W}/岸_蜡.npz', o=o, base=base[0, 0], rim=rim.astype(np.float32), lit=lit.astype(np.float32), kept=kept, want=want)
    print('蜡 补好了', o.shape, '留他的', round(float(kept.mean()), 3), '补', round(float(hole.mean()), 3), flush=True)
    finish()


def finish():
    """补出来的地方棱不够亮：把 veins 的棱再描一遍，跟他图上一样细、一样断断续续。"""
    z = np.load(f'{p.W}/岸_蜡.npz')
    o, kept, want, rim, lit = (z[q] for q in ('o', 'kept', 'want', 'rim', 'lit'))
    H, W = kept.shape
    G = lambda v, sig: np.stack([ni.gaussian_filter(v[..., i], sig) for i in range(v.shape[-1])], -1) if v.ndim == 3 else ni.gaussian_filter(v, sig)
    f4 = lambda v: v.astype(np.float32)
    # 底色：挨着他的图就接着他的明暗，越往外越回到那一行的平均
    row = (o * kept[..., None]).sum(1) / np.maximum(kept.sum(1), 1)[:, None]
    got = kept.sum(1) > 60
    row = G(np.stack([np.interp(np.arange(H), np.where(got)[0], row[got, i]) for i in range(3)], -1)[:, None], (6, 0))
    near = f4(kept)[..., None]
    low = (G(o * near, (5, 90)) + .12 * row) / (G(near, (5, 90)) + .12)
    yy, xx = np.mgrid[0:H, 0:W]
    broken = ss(-.35, .45, k.fbm(np.stack([xx / 130., yy / 26., 0. * xx], -1), 21, 3))
    line = np.clip(G(rim, (.8, 1.6)) - .55 * G(rim, (5, 12)), 0, 1.2) * broken
    soft = G(lit, (2, 4)) - G(lit, (16, 40))
    more = 1.25 * (o - G(o, (5, 9))) + (LINE * line + SOFT * soft)[..., None] * np.array([1.0, .965, .915])
    ext = low + more
    # 第二张：他那片地是对着他那个镜头画的，走开以后纹路会竖起来，不好看。所以镜头往右走开就慢慢换成这张，纹路从右边那头借
    t = ss(9., 15., X0 + (np.arange(W) + .5) / PX)[None, :, None]
    land = want | kept
    edge = ni.gaussian_filter1d(np.where(land.any(0), land.argmax(0), H - 1).astype(np.float32), 30)          # 每一列的岸从第几行开始：借来的那列岸窄，上下拉开到一样宽
    src = np.minimum(np.arange(W) + int(27 * PX), W - 1)
    rows = edge[src] + (yy - edge) * (H - edge[src]) / (H - edge)
    lent = np.stack([ni.map_coordinates(more[..., i], [rows, np.broadcast_to(src, rows.shape)], order=1, mode='nearest') for i in range(3)], -1)
    calm = ss(0, 14, ni.distance_transform_edt(land, sampling=(1, .12)))[..., None]          # 靠水那一线纹路收掉，才化得进水里
    b = low + (lent * (1 - t) + more * t) * calm
    m = np.clip(G(f4(ni.binary_dilation(~kept & want, iterations=6)), 4), 0, 1)[..., None]
    o = o * (1 - m) + ext * m
    # 岸外头、浅水底下：接着岸边的颜色慢慢淡成一片素的，别留一道硬边；他图上还看得见的那一条，直接用他的
    far = ni.distance_transform_edt(~land, sampling=(1, .12))[..., None]
    lf = f4(land)[..., None]
    out = lambda q: np.where(land[..., None], q, z['base'] + (G(q * lf, (7, 60)) / (G(lf, (7, 60)) + 1e-3) - z['base']) * np.exp(-(far / 11) ** 2))
    x, at = lay()[2::2]
    shown = at(poly(SHALLOW, 5, 1)[..., None], 1) * ((x > 0) & (x < 1343))[..., None]
    o = out(o)
    o += (at(photo(), 3) - o) * shown
    for n, q in (('', o), ('2', out(b))):
        Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{p.W}/岸_蜡{n}.png')


def bake(name):
    x0, x1, r0, r1, w, l, dy = PART[name]
    w, l = w // Q, l // Q
    c = CAM
    y0, y1 = c.f * (c.hc - .6) / (r0 - c.yh) - c.D - .3, c.f * (c.hc + 1.75) / (r1 - c.yh) - c.D
    x, y = x0 + (np.arange(w) + .5) * (x1 - x0) / w, np.arange(y0, y1, dy)
    z = ground(*np.meshgrid(x[::8], y))
    J = r.view(z, c, y0 + c.D, dy, r0, (r1 - r0) / l, l)
    J = np.where(J < 0, len(y) - 2, J)
    X, row = np.meshgrid(x, r0 + (np.arange(l) + .5) * (r1 - r0) / l)
    fine = 1 + .05 * k.fbm(np.stack([X * 3 + row * .10, X * 9 - row * .8, 0 * X], -1), 3, 4)[..., None]
    for n in ('', '2') if x0 < 10 else ('',):
        a = np.asarray(Image.open(f'{p.W}/岸_蜡{n}.png'), np.float32) / 255
        q = np.stack([ni.map_coordinates(a[..., i], [row - TOP - .5, (X - X0) * PX - .5], order=3, mode='nearest') for i in range(3)], -1)
        q = q + .5 * (q - np.stack([ni.gaussian_filter(q[..., i], (2.2 / Q, 1.6 / Q)) for i in range(3)], -1))          # 放大以后补一点锐度和细纹
        r.png(f'岸_色{n}_{name}.png', (q * fine)[::-1], True)
    np.savez(f'{p.W}/岸_{name}.npz', X=x[::8].astype(np.float32), Y=(y0 + J * dy).astype(np.float32), Z=r.pick(z, J).astype(np.float32), h=z[::2], x=x[::8], y=y[::2])
    print(name, '高', round(float(z.min()), 2), round(float(z.max()), 2), '亮', np.round(np.percentile(q.mean(-1), [5, 50, 95]) * 10, 1), flush=True)


def depth_map():
    """水有多深：给水面用，浅处透明。盖住 X −40..72、Y −6..50。"""
    x, y = np.linspace(-40, 72, 1024), np.linspace(-6, 50, 512)
    X, Y = np.meshgrid(x, y)
    h = ground(X, Y)
    r.png('岸_水深.png', np.clip((CAM.sea - h + .10) / .60, 0, 1)[::-1, :, None].repeat(3, -1), True)


# ---- 蜡山：直接取图 ----
def poly(P, soft=1.2, up=2, w=1344):
    m = Image.new('L', (w * up, 768 * up), 0)
    ImageDraw.Draw(m).polygon([(x * up, y * up) for x, y in P], fill=255)
    return ni.gaussian_filter(np.asarray(m, np.float32) / 255, soft * up)


# 每层：轮廓（图上的像素）、往下补到哪儿、远近怎么算
NEAR = [(-8, 427), (30, 428), (62, 434), (100, 446), (130, 456), (165, 470), (200, 490), (235, 513), (262, 537), (292, 563), (330, 588), (362, 604), (392, 610), (418, 615), (440, 632), (470, 661), (497, 688), (520, 716), (545, 748), (562, 776), (-8, 776)]
FOLD = [(-8, 257), (14, 260), (45, 266), (70, 277), (92, 290), (112, 312), (130, 338), (148, 366), (162, 396), (176, 425), (190, 452), (212, 478), (242, 492), (290, 506), (340, 517), (400, 528), (460, 537), (520, 545), (600, 550), (700, 552), (700, 680), (-8, 680)]
BACK = [(-8, 338), (12, 326), (34, 311), (50, 302), (62, 295), (80, 280), (110, 272), (136, 271), (158, 282), (178, 306), (190, 314), (215, 304), (240, 299), (258, 298), (274, 312), (300, 332), (330, 345), (352, 338), (366, 358), (400, 372), (440, 378), (480, 388), (470, 396), (560, 399), (700, 402), (610, 430), (430, 434), (300, 436), (200, 440), (170, 425), (-8, 425)]


def spread(a, m, n=6):
    """把 m 里头的颜色往外糊一圈，贴图边上才不漏底色。"""
    b, w = a * m[..., None], m.copy()
    out = b.copy()
    for i in range(n):
        g = 2.0 ** i
        bb = np.stack([ni.gaussian_filter(b[..., c], g) for c in range(3)], -1)
        ww = ni.gaussian_filter(w, g)
        need = (m < .5) & (ww > 1e-3) & (out.sum(-1) == 0)
        out[need] = (bb / np.maximum(ww, 1e-4)[..., None])[need]
    return np.where((m > .5)[..., None], a, out)


def hills():
    """三层蜡山各出一张带透明的图，放大一倍。前头的山挡住后头的那一块，照着后头露出来的山面补。"""
    from fill import fill
    a = photo()
    Y, X = np.mgrid[0:768, 0:1344].astype(np.float32)
    near, fold, back = (poly(q, .5, 1) for q in (NEAR, FOLD, BACK))
    fold += (poly(FOLD, 5, 1) - fold) * ss(230, 340, X)          # 褶山淌平了伸进水里的那一段，边上是化开的
    fade = (1 - ss(430, 655, X + 18 * k.noise1w(Y / 14., 2))) * (1 - ss(575, 645, Y + (X - 420) * .10))          # 褶山往右、往下淡进地面
    layers = (('近', near, near > .6, (0, 420, 576, 768)),
              ('褶', np.maximum(fold, near * (Y < 640)) * fade, (fold > .6) & (near < .02), (0, 250, 688, 652)),
              ('远', np.maximum(back, fold * (Y > 300) * (X > 62)) * (1 - ss(430, 690, X)) * (1 - ss(-1.5, 1.5, Y - np.interp(X, (56, 120, 200, 260), (401, 407, 428, 445)) - 2.5 * k.noise1w(X / 17., 6))), (back > .6) & (fold < .02), (0, 262, 700, 442)))
    for n, al, seen, (x0, y0, x1, y1) in layers:
        cut = (slice(y0, y1), slice(x0, x1))
        c = spread(a[cut], seen[cut].astype(np.float32), 3)
        hidden = ni.binary_dilation(al[cut] > .01, iterations=12) & ~ni.binary_dilation(seen[cut], iterations=2)          # 轮廓外头也补一圈，不然边上照着黑底补，发黑
        if hidden.sum() > 500:
            c = fill(c, hidden, ni.binary_erosion(seen[cut], iterations=1), span=60, levels=5)
        q = np.concatenate([spread(c, (al[cut] > .003).astype(np.float32), 4), al[cut][..., None]], -1)
        q = np.stack([ni.zoom(q[..., i], 2, order=3, grid_mode=True, mode='nearest') for i in range(4)], -1)
        yy, xx = np.mgrid[0:q.shape[0], 0:q.shape[1]] / 2.
        q[..., :3] *= 1 + .035 * k.fbm(np.stack([xx / 5, yy / 7, 0 * xx], -1), 3, 4)[..., None]
        r.png(f'岸_山_{n}.png', q, True)
    print('山 好了', flush=True)


def wisps():
    """水面上横着的细絮（R）、斜着的丝（G）。四边接得上。"""
    H, W = 512, 1024
    q = np.random.default_rng(5)
    kx, ky = np.fft.rfftfreq(W) * W, (np.fft.fftfreq(H) * H)[:, None]
    def haze(long, slant, power):
        s = np.fft.rfft2(q.normal(size=(H, W))) / (6. + (np.abs(kx + slant * ky) * long) ** 2 + ky ** 2) ** (power / 2)
        v = np.fft.irfft2(s, (H, W))
        return v / v.std()
    yy, xx = np.mgrid[0:H, 0:W]
    bend = 9 * haze(1.0, 0, 3.4)
    warp = lambda v: ni.map_coordinates(v, [yy + bend, xx], order=1, mode='wrap')
    a = warp(haze(13, 0, 1.7))
    b = np.maximum(warp(np.exp(-np.abs(haze(9, .5, 2.4)) * 5)), warp(np.exp(-np.abs(haze(9, -.35, 2.4)) * 5)))
    r.png('岸_水纹.png', np.stack([np.clip(.5 + .17 * a, 0, 1), np.clip(b, 0, 1), 0 * a], -1), True)


# ---- 白石柱、水上那团亮雾 ----
# 两簇：近的石柱 54.6 米、远的 76.6 米。柱子、倒影、雾气一起从图上取下来，按各自的远近立着，镜头横着走时一起动。
BIG = [(1255, 106.4), (1261.4, 108.6), (1268.6, 113.6), (1271.4, 120.7), (1272.9, 130.7), (1274, 142), (1273.6, 158), (1272.4, 165), (1270.7, 167.5), (1271.4, 172), (1273.6, 176.4), (1274.7, 195), (1275.3, 223.6), (1275.7, 266), (1276.1, 300), (1276.4, 328.6), (1276.4, 364), (1277.9, 371.4), (1278.9, 400), (1279.3, 428.6), (1280.7, 437), (1284.3, 450), (1290, 461.4), (1298.6, 470), (1307, 477), (1311.4, 478), (1321.4, 483), (1330, 485.3), (1304.3, 486.4), (1270, 487), (1240, 485.7), (1211.4, 483), (1195.7, 480.3), (1204.3, 477), (1220, 475.7), (1230, 468.6), (1235.7, 460), (1240, 451.4), (1242.6, 440), (1244, 428.6), (1243.9, 371.4), (1243.9, 300), (1243.1, 266), (1243.1, 229), (1244.3, 223.6), (1244.3, 175), (1246.1, 171.4), (1245.4, 163.6), (1244, 155), (1244, 132), (1245, 128.6), (1245, 119.3)]
SMALL = [(1065.2, 335.8), (1071.1, 340.6), (1073.4, 347.2), (1073.9, 369.4), (1074.1, 402.8), (1074.4, 436.1), (1076.7, 448.3), (1080.6, 456.1), (1086.1, 460.3), (1046.1, 460.6), (1051.7, 457.2), (1056.1, 451.7), (1058.9, 442.8), (1060, 425), (1060.1, 391.7), (1060.3, 358.3), (1060.8, 341.7)]
MIST = dict(远=(970, 326, 1222, 640), 近=(1140, 98, 1344, 668))          # 从图上取哪一块


def mist():
    big = photo()
    Y, X = np.mgrid[0:768, 0:1344].astype(np.float32)
    X += 12 * k.noise1w(Y / 23., 8) + 5 * k.noise1w(Y / 6., 9)          # 雾边别齐着一条竖线
    for n, pole, l, rr, foot in (('远', SMALL, (975, 1040), (1168, 1220), 461), ('近', BIG, (1145, 1205), (1258, 1330), 486)):
        m = poly(pole, .45, 1)
        veil = ss(*l, X) * (1 - ss(*rr, X)) * ss(398, 432, Y) * (1 - ss(foot + 70, foot + 165, Y + 14 * k.noise1w(X / 26., 4)))
        q = np.concatenate([np.where((m > .02)[..., None], spread(big, (m > .7).astype(np.float32), 3), big), np.maximum(m, veil)[..., None]], -1)
        x0, y0, x1, y1 = MIST[n]
        q = q[y0:y1, x0:x1]
        q = np.stack([ni.zoom(q[..., i], 2, order=3, grid_mode=True, mode='nearest') for i in range(4)], -1)
        q[..., :3] += .4 * (q[..., :3] - np.stack([ni.gaussian_filter(q[..., i], 1.6) for i in range(3)], -1))
        yy, xx = np.mgrid[0:q.shape[0], 0:q.shape[1]] / 2.
        q[..., :3] *= 1 + .05 * k.fbm(np.stack([xx / 2.2, yy / 16., 0 * xx], -1), 5, 4)[..., None] * np.clip(q[..., 3:], 0, 1)
        r.png(f'岸_雾_{n}.png', q, True)
    print('柱 雾 好了', flush=True)


if __name__ == '__main__':
    os.makedirs(f'{p.W}/出', exist_ok=True)
    for q in sys.argv[1:] or ['蜡', '山', '雾'] + list(PART):
        if q in PART:
            bake(q)
        else:
            {'蜡': wax, '描': finish, '山': lambda: (hills(), depth_map(), wisps()), '雾': mist}[q]()
