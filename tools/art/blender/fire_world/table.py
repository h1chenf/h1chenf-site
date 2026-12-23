"""图二：灰里的球桌，彩蛋房。
桌子按图上量的真尺寸搭低面数模型，颜色从用户图上照镜头位置投回去（进引擎时逐点算）；镜头从远处推到他图上那个位置，
推到底和他的图一样，推的过程里桌子是真的立体。图上看不见的面补一点暗木色。
用法：table.py [照片 灰地]"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ni

import kit as k
import plan as p
import relief as r
from kit import ss

CAM = p.CAM['桌']
# 图上量的四个角（X、离镜头几米）：近、左、远、右。他那张图的透视自己有点对不上，所以外帮、里帮、腿各按各的位置放，不硬凑成方的
OUTER = np.array([(.476, 4.378), (-1.583, 5.826), (-.610, 7.207), (1.551, 5.746)]) - [0, CAM.D]
INNER = np.array([(.414, 4.432), (-1.349, 5.944), (-.520, 6.870), (1.235, 5.360)]) - [0, CAM.D]
L, W = 2.56, 1.71
TOP, CLOTH, FASCIA, APRON = .800, .764, .645, .500          # 台边顶、台呢、外帮下沿、里帮下沿
RAIL = .115
LEGS = dict(近=(802.5, 687.5), 右=(988.7, 637.5), 左=(363, 601), 中=(572.5, 639), 后左=(503.8, 562), 后中=(742, 592))          # 图上：腿的中线、脚底在第几行
FOOT = [(.052, 0), (.054, .030), (.058, .036), (.064, .062), (.059, .085), (.0805, .198), (.0857, .250), (.084, .262), (.066, .281), (.079, .317), (.068, .352), (.0865, .391), (.084, .410)]          # 腿的半径、高
POCKETS = dict(近=(.4165, 4.495), 边=(-.541, 5.186), 左=(-1.450, 5.800), 右=(1.382, 5.630))          # 袋口中线：X、离镜头几米


def world(a, b, z, Q=OUTER):
    """顺长边走 a 米、顺短边走 b 米、高 z 的点在哪儿。"""
    a, b, z = np.broadcast_arrays(*(np.asarray(v, float) for v in (a, b, z)))
    s, t = a[..., None] / L, b[..., None] / W
    return np.concatenate([(1 - s) * (1 - t) * Q[0] + s * (1 - t) * Q[1] + s * t * Q[2] + (1 - s) * t * Q[3], z[..., None]], -1)


def sheet(P, n, m):
    """四个角 → n×m 的格子。"""
    s, t = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, m + 1), indexing='ij')
    a, b, c, d = (np.asarray(q, float) for q in P)
    s, t = s[..., None], t[..., None]
    return k.grid((1 - s) * (1 - t) * a + s * (1 - t) * b + s * t * c + (1 - s) * t * d)


def mesh():
    """返回 {名字: M}。"""
    o = dict(台=k.M(), 帮=k.M(), 腿=k.M(), 袋=k.M(), 球=k.M())
    q, c = RAIL, .115          # 台边多宽；四个角被袋口切掉多少
    ring = [(0, 0), (L, 0), (L, W), (0, W)]
    inn = [(q, q), (L - q, q), (L - q, W - q), (q, W - q)]
    for i in range(4):
        a0, a1, c0, c1 = (np.array(v, float) for v in (ring[i], ring[(i + 1) % 4], inn[i], inn[(i + 1) % 4]))
        t = (a1 - a0) / np.abs(a1 - a0).max()
        e0, e1 = a0 + t * c, a1 - t * c
        n = 26 if i % 2 == 0 else 15
        o['台'].put(sheet([world(*e0, TOP - .004), world(*e1, TOP - .004), world(*c1, TOP), world(*c0, TOP)], n, 2))
        o['台'].put(sheet([world(*c0, TOP), world(*c1, TOP), world(*c1, CLOTH), world(*c0, CLOTH)], n, 1))
        back = a0 + c * (ring[i - 1] - a0) / np.abs(ring[i - 1] - a0).max()          # 上一条边在这个角断开的地方
        o['台'].put(sheet([world(*back, TOP - .004), world(*e0, TOP - .004), world(*c0, TOP), world(*c0, TOP)], 2, 2))
        for u, v, m in ((e0, e1, n), (back, e0, 2)):
            o['帮'].put(sheet([world(*u, FASCIA), world(*v, FASCIA), world(*v, TOP - .004), world(*u, TOP - .004)], m, 3))
        o['帮'].put(sheet([world(*a0, APRON, INNER), world(*a1, APRON, INNER), world(*a1, FASCIA, INNER), world(*a0, FASCIA, INNER)], n, 3))
        o['帮'].put(sheet([world(*a0, FASCIA, INNER), world(*a1, FASCIA, INNER), world(*e1, FASCIA), world(*e0, FASCIA)], n, 1))
    o['帮'].put(sheet([world(0, 0, APRON, INNER), world(0, W, APRON, INNER), world(L, W, APRON, INNER), world(L, 0, APRON, INNER)], 6, 10))
    o['台'].put(sheet([world(q, q, CLOTH), world(L - q, q, CLOTH), world(L - q, W - q, CLOTH), world(q, W - q, CLOTH)], 24, 14))
    turn = np.arctan2(*(OUTER[1] - OUTER[0])[::-1])
    flute = lambda z, a: 1 + np.where((z > .09) & (z < .245), -.05 * (.5 - .5 * np.cos(a * 14)), 0)
    for n, (x, y) in LEGS.items():
        d = CAM.f * CAM.hc / (y - CAM.yh) + .05
        at = np.array([(x - 672) / CAM.f * d, d - CAM.D, 0])
        prof = np.array(FOOT)
        z = np.unique(np.r_[prof[:, 1], np.linspace(.09, .25, 5)])
        o['腿'].put(k.lathe(np.stack([np.interp(z, prof[:, 1], prof[:, 0]), z], 1), 28, flute, caps=False), k.move(at))
        s = .078
        o['腿'].put(k.box((-s, -s, .405), (s, s, APRON + .02)), k.move(at, 1, turn))
        o['腿'].put(k.box((-s * 1.06, -s * 1.06, APRON), (s * 1.06, s * 1.06, FASCIA)), k.move(at, 1, turn))
    for n, (x, d) in POCKETS.items():
        at = np.array([x, d - CAM.D, 0])
        R = np.array([(.0, .509), (.012, .512), (.012, .530), (.006, .538), (.020, .552), (.043, .560), (.045, .572), (.058, .640), (.063, .683), (.086, .684), (.095, .686), (.096, .764), (.104, .770), (.108, .785), (.104, .800), (.085, .806)])
        o['袋'].put(k.lathe(R, 20, caps=False), k.move(at))
    d = 4.42
    o['球'].put(k.ball(((816.6 - 672) / CAM.f * d, d - CAM.D, CAM.hc - (433.6 - CAM.yh) / CAM.f * d), .0385, 18))
    return o


def look(V):
    """世界里的点 → 图上的 x、y，离镜头多远。"""
    return np.c_[p.px('桌', V), V[:, 1] + CAM.D]


def whole(parts):
    Vs, Fs, n = [], [], 0
    for m in parts:
        V, F, *_ = m.tris()
        Vs.append(V)
        Fs.append(F + n)
        n += len(V)
    return np.vstack(Vs), np.vstack(Fs)


def seen(parts):
    """每个点从他那个镜头看得见几成；顺便给桌子在图上的剪影（放大一倍）。台面整片都看得见，不用算。"""
    V, F = whole(parts.values())
    P = look(V)
    Z, I = r.raster(np.c_[P[:, :2] * 2, P[:, 2]], F, 2688, 1536)
    far = ni.maximum_filter(Z, 5)
    x, y = np.clip((P[:, 0] * 2).astype(int), 0, 2687), np.clip((P[:, 1] * 2).astype(int), 0, 1535)
    eye = (P[:, 2] < far[y, x] + .05).astype(np.float32)
    eye[:parts['台'].n] = 1
    return eye, I >= 0


def picture():
    return np.asarray(Image.open(f'{p.W}/ref_桌.png').convert('RGB'), np.float32) / 255


LAMP = [(604.2, 180.5), (606.7, 182.8), (636.7, 184.7), (670, 185.2), (703, 184.4), (723, 182), (736.7, 179.2), (734.7, 175.3), (730.8, 165), (725.8, 153.3), (720, 141.7), (711.7, 134.2), (700, 130), (694.2, 125.8), (690, 121.7), (689, 118.7), (694, 116.7), (693, 115), (688.3, 114.7), (685.3, 110), (684, 105), (689, 102.5), (688, 101.3), (684, 100.8), (683.8, 92.5), (680, 90), (678.3, 85.8), (673.3, 83.3), (672.5, 77), (678, 72), (678.6, 65), (675, 59.5), (673.4, 57), (673.4, 51), (674.6, 46), (674.4, 39), (672.6, 36), (672.6, 26), (674.4, 22), (674.4, 13), (672.6, 9), (672.6, -2), (668.6, -2), (668.6, 9), (667.4, 13), (667.6, 22), (669.4, 26), (669.4, 36), (667.4, 39), (667.4, 46), (668.8, 51), (668.8, 57), (666, 59.5), (663, 65), (663.8, 72), (669, 77), (668.3, 83.3), (663.3, 85.8), (662, 90), (657.5, 92.5), (657, 100.8), (653, 101.7), (653.3, 103), (656.7, 104.2), (655.8, 110), (653.3, 114.2), (645.8, 116.7), (646.7, 118), (651.7, 118.7), (650, 124.2), (645, 128.3), (635, 133.3), (625, 140.8), (617.5, 151.7), (612.5, 163.3), (609.2, 174.2)]
LINK = (10, 37)          # 链子一节：图上第几行到第几行，往上接着用
BEAM = (520, 0, 824, 396)          # 灯罩底下那团光取哪一块


def poly(P, soft=.5):
    m = Image.new('L', (1344 * 4, 768 * 4), 0)
    ImageDraw.Draw(m).polygon([((x + .5) * 4, (y + .5) * 4) for x, y in P], fill=255)
    return ni.gaussian_filter(np.asarray(m.resize((1344, 768), Image.BOX), np.float32) / 255, soft)


def soak(a, m):
    """m 是能用的地方。别处从四周一层层糊进来，给没有细节的雾和黑天用。"""
    o = np.zeros_like(a)
    left = np.ones(m.shape, np.float32)
    for g in (3, 8, 20, 50, 110):
        w = ni.gaussian_filter(m.astype(np.float32), g)
        b = np.stack([ni.gaussian_filter(a[..., i] * m, g) for i in range(3)], -1) / np.maximum(w, 1e-5)[..., None]
        t = np.clip(w * 3, 0, 1) * left
        o += b * t[..., None]
        left -= t
    return o + b * left[..., None]


def photo():
    """三张：桌子（颜色往外糊一圈，边上才不漏底色）、没有桌子没有灯的空场、灯和灯光。"""
    from fill import fill
    from shore import spread
    a = picture()
    _, on2 = seen(mesh())
    big = np.stack([ni.zoom(a[..., i], 2, order=3, grid_mode=True, mode='nearest') for i in range(3)], -1)
    big = np.clip(big + .5 * (big - np.stack([ni.gaussian_filter(big[..., i], 1.7) for i in range(3)], -1)), 0, 1)
    yy, xx = np.mgrid[0:1536, 0:2688] / 2.
    big *= 1 + .05 * k.fbm(np.stack([xx / 2.6, yy / 2.6, 0 * xx], -1), 5, 3)[..., None]
    x0, y0, x1, y1 = BOX
    cut = (slice(2 * y0, 2 * y1), slice(2 * x0, 2 * x1))
    q = spread(big[cut], ni.binary_erosion(on2, iterations=3)[cut].astype(np.float32), 5)
    r.png('桌_桌子.png', q, True)
    # 空场
    on = ni.binary_dilation(on2[::2, ::2] | on2[1::2, 1::2], iterations=6)
    on |= np.roll(on, 7, 0)
    Y, X = np.mgrid[0:768, 0:1344]
    lamp = (X > BEAM[0]) & (X < BEAM[2]) & (Y < 392)
    e = a.copy()
    top = Y < 452
    soft = soak(a, ~(on | lamp) & top)
    hole = on & ~top
    e = np.where(((on | lamp) & top)[..., None], soft, e)
    g = np.random.default_rng(3).normal(0, .004, (768, 1344, 1))
    e = np.where(((on | lamp) & top)[..., None], e + g, e).astype(np.float32)
    f = fill(e[430:], hole[430:], ~hole[430:] & (Y[430:] > 455), span=70, levels=5, first=soak(e, ~hole)[430:].astype(np.float32))
    e[430:] = f
    t = ss(440, 470, Y)[..., None]
    e = np.where(on[..., None], e * t + soft * (1 - t), e)
    # 灯：罩子和链子连剪影取下来；光是「图减去空场」，在屏幕颜色上加
    m = poly(LAMP)
    x0, y0, x1, y1 = 596, 0, 746, 192
    c = spread(a, (m > .85).astype(np.float32), 3)
    c = np.concatenate([c, m[..., None]], -1)[y0:y1, x0:x1]
    r.png('桌_灯.png', np.stack([ni.zoom(c[..., i], 2, order=3, grid_mode=True, mode='nearest') for i in range(4)], -1), True)
    body = ni.binary_dilation(m > .02, iterations=3) | on
    d = np.maximum(a - e, 0)
    d = np.where(body[..., None], soak(d.astype(np.float32), ~body & lamp), d)
    x0, y0, x1, y1 = BEAM
    edge = (1 - ss(45, 150, np.abs(X - 672))) * (1 - ss(y1 - 40, y1, Y)) * ss(-20, 110, Y)
    d = d * edge[..., None]
    e = np.where((lamp & ~body)[..., None], a - d, e)
    r.png('桌_光.png', d[y0:y1, x0:x1], True)
    up = e[:300].astype(np.float32)
    up[256:] = up[250:256].mean(0)
    r.png('桌_空场.png', np.stack([ni.zoom(up[..., i], 2, order=1, grid_mode=True, mode='nearest') for i in range(3)], -1), True)
    # 地：天边往下的都贴回地面上。左右、下头照着多接一圈，镜头推过来的路上才不露边
    x0, y0, x1, y1 = FLOOR
    q = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
    m = np.ones(q.shape[:2], bool)
    q[:768 - y0, -x0:1344 - x0] = e[y0:]
    m[:768 - y0, -x0:1344 - x0] = False
    ok = ~m
    ok[:768 - y0, -x0:1344 - x0] &= ~on[y0:]
    q = fill(q, m, ok, span=np.where(np.arange(y0, y1) > 740, 150, 10), levels=5)
    r.png('桌_地.png', np.stack([ni.zoom(q[..., i], 2, order=3, grid_mode=True, mode='nearest') for i in range(3)], -1), True)
    print('桌 照片好了', flush=True)


BOX = (262, 364, 1090, 700)          # 桌子在图上占哪一块
FLOOR = (-240, 257, 1584, 896)          # 地那张图盖住图上哪一块


TILE, TX, TY = 10., 128, 64          # 外头的灰地：一块几米见方、一米几个点（横、竖）


def ash():
    """他图外头的地：把他图上那片灰地摊平当样子，补出一块四边接得上的十米见方；再出一张大片深浅的图，一亮一暗不重复。"""
    from fill import fill
    a = picture()
    _, on2 = seen(mesh())
    bad = ni.binary_dilation(on2[::2, ::2], iterations=9)
    for x, y, w, h in ((225, 585, 80, 70), (1092, 650, 75, 80), (960, 500, 400, 72), (300, 500, 400, 72)):
        bad[max(y - h, 0):y + h, max(x - w, 0):x + w] = True
    n, m = int(TILE * TX), int(TILE * TY)
    sx, sy = 690, 176          # 样子：X ±2.7 米，离镜头 4.02 到 6.7 米
    X, D = np.meshgrid((np.arange(sx) + .5) / TX - 2.7, 4.02 + (np.arange(sy) + .5) / TY)
    x, y = 672 + CAM.f * X / D, CAM.yh + CAM.f * CAM.hc / D
    s = np.stack([ni.map_coordinates(a[..., i], [y - .5, x - .5], order=1, mode='nearest') for i in range(3)], -1)
    good = (x > 2) & (x < 1342) & (y < 766) & (ni.map_coordinates(bad.astype(np.float32), [y - .5, x - .5], order=1) < .01)
    # 大样：两张四方连续的噪声，碎灰一片片横着
    q = np.random.default_rng(4)
    kx, ky = np.fft.rfftfreq(n) * n, (np.fft.fftfreq(m) * m)[:, None]
    def tide(lx, ly, pw):
        v = np.fft.irfft2(np.fft.rfft2(q.normal(size=(m, n))) / (8. + (kx * lx) ** 2 + (ky * ly) ** 2) ** (pw / 2), (m, n))
        return v / v.std()
    big = tide(1.3, .8, 1.9)
    guide = np.zeros((sy + 8 + m, n), np.float32)
    lum = s @ np.array([.3, .59, .11])
    fine = lambda v: ni.gaussian_filter(v, 2) - ni.gaussian_filter(v, 25)
    base = np.where(good, lum, lum[good].mean())
    guide[:sy, :sx] = fine(base)
    guide[sy + 8:] = np.interp(big, np.sort(big.ravel())[::997], np.percentile(guide[:sy, :sx][good], np.linspace(0, 100, len(big.ravel()[::997]))))
    c = np.zeros(guide.shape + (3,), np.float32)
    c[:sy, :sx] = s
    ok = np.zeros(guide.shape, bool)
    ok[:sy, :sx] = good
    hole = np.zeros_like(ok)
    hole[sy + 8:] = True
    mean = s[good].mean(0)
    o = fill(c, hole, ok, guide, .35, 10 ** 4, 3, 4, first=(mean + guide[..., None]).astype(np.float32))[sy + 8:]
    # 四边接上：挪半块，把当中那个十字重补一遍
    o = np.roll(o, (m // 2, n // 2), (0, 1))
    g2 = np.roll(guide[sy + 8:], (m // 2, n // 2), (0, 1))
    cross = np.zeros((m, n), bool)
    cross[m // 2 - 9:m // 2 + 9] = cross[:, n // 2 - 14:n // 2 + 14] = True
    o = fill(o, cross, ~cross, g2, .2, 10 ** 4, 3, 3, first=o)
    # 样子在灯底下，偏黄；外头的地照他图两边的灰来，只留金点的颜色
    l = o @ np.array([.3, .59, .11])
    gold = ss(.05, .16, o[..., 0] - o[..., 2])[..., None]
    side = a[620:760, 10:150].reshape(-1, 3).mean(0)
    o = (l[..., None] * side / side.mean()) * (1 - gold) + o * gold
    o = np.clip(o + .8 * (o - np.stack([ni.gaussian_filter(o[..., i], 3, mode='wrap') for i in range(3)], -1)), 0, 1)
    for ax, wide in ((1, 14), (0, 40)):          # 每一行、每一列的明暗拉平，不然铺开了有一条横着的黑带
        line = ni.gaussian_filter1d(o.mean((ax, 2)), wide, mode='wrap')
        o = o * np.expand_dims(line.mean() / line, (ax, 2))
    r.png('桌_灰.png', np.stack([ni.zoom(o[..., i], (2, 1), order=1, grid_mode=True, mode='grid-wrap') for i in range(3)], -1), True)
    v = np.clip(.5 + .22 * tide(1, 1, 2.6), 0, 1)
    grit = np.clip(.5 + .20 * tide(1.0, 1.0, 1.1), 0, 1)
    v = np.stack([v, grit, 0 * v], -1)
    r.png('桌_深浅.png', np.stack([ni.zoom(v[..., i], (1, .5), order=1, grid_mode=True, mode='grid-wrap') for i in range(3)], -1), True)
    # 人身后垫一层薄雾，黑主角站到桌边才看得出来
    yy, xx = np.mgrid[0:256, 0:384]
    f = k.fbm(np.stack([xx / 70., yy / 38., 0. * xx], -1), 8, 5)
    v = np.clip(1 - np.hypot((xx - 192) / 192., (yy - 140) / 128.), 0, 1) ** 1.3 * (1 + .55 * f)
    r.png('桌_薄雾.png', np.clip(v, 0, 1.4)[..., None] * np.array([.068, .066, .063]), True)
    print('桌 灰地好了', np.round(np.percentile(o.mean(-1) * 10, [5, 50, 95]), 2), flush=True)


def fog():
    """雾门用的浓雾（四方连续）：一团不匀的灰，顺着一圈圈打转的风揉开，再照灯在左上方算明暗。红是浓淡，绿是亮暗。"""
    q = np.random.default_rng(21)
    n = 1024
    kx, ky = np.fft.rfftfreq(n) * n, (np.fft.fftfreq(n) * n)[:, None]
    def cloud(lo, pw):
        v = np.fft.irfft2(np.fft.rfft2(q.normal(size=(n, n))) / (lo + kx ** 2 + ky ** 2) ** (pw / 2), (n, n))
        return v / v.std()
    def blow(v, psi, step, times):
        gy, gx = [(np.roll(psi, -1, i) - np.roll(psi, 1, i)) / 2 for i in (0, 1)]
        s = np.sqrt((gx ** 2 + gy ** 2).mean())
        y, x = np.mgrid[0:n, 0:n].astype(np.float64)
        at = lambda a, y, x: ni.map_coordinates(a, [y, x], order=1, mode='grid-wrap')
        for _ in range(times):
            y, x = y + at(gx, y, x) / s * step, x - at(gy, y, x) / s * step
        return ni.map_coordinates(v, [y, x], order=3, mode='grid-wrap')
    v = cloud(10., 2.5) + .10 * cloud(200., 1.8)
    for lo, pw, step, times in ((14., 4.6, 9., 9), (90., 4.4, 4., 8)):
        v = blow(v, cloud(lo, pw), step, times)
    rank = np.argsort(np.argsort(v.ravel())).reshape(n, n) / n ** 2          # 摊匀成 0..1，着色器里好拿来当门槛
    v = ni.gaussian_filter(rank, 1.2, mode='wrap')
    lit = np.full((n, n), .5)
    for g, w in ((3, .5), (8, .7), (22, 1.0)):
        b = ni.gaussian_filter(v, g, mode='wrap')
        lit += w * (b - np.roll(b, (int(g * 1.1), int(g * 1.1)), (0, 1)))
    r.png('桌_雾.png', np.stack([v, np.clip(lit, 0, 1), 0 * v], -1), True)
    # 垫在远处当雾色的底图：天边往上照他的，往下接着天边那一行
    a = np.asarray(Image.open(f'{p.W}/出/桌_空场.png').convert('RGB').resize((336, 75), Image.BOX))
    Image.fromarray(np.vstack([a, np.repeat(a[-1:], 117, 0)])).save(f'{p.W}/出/雾_桌.png')
    print('桌 雾好了', flush=True)


if __name__ == '__main__':
    os.makedirs(f'{p.W}/出', exist_ok=True)
    for q in sys.argv[1:] or ('照片', '灰地', '雾'):
        dict(照片=photo, 灰地=ash, 雾=fog)[q]()
