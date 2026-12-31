"""每间房一幅小画：涂黑的影子，直接站在纸上。每样单独一张（多浓、盖住多少），游戏里哪间去过就摆哪间。

一间房两张：编号加 g 是它的地，编号本身是地上的东西。他站在那间的时候，地上的东西换成当场从游戏里拍的。
地区画和整张图是同一套笔画：整张图缩到四成，线加粗，细碎的不画（far）。
python3 things.py <毛笔字体.woff2> <模型夹子>，写进 WORK/things.pkl。
"""
import pickle
import sys
import time

import layout as LY
from kit import *

FONT, MODELS = sys.argv[1:3]
SHOP = (352.0, 785.0, 200.0, 65.4)                                          # 修锁铺屋里那一格：左、上、宽、高。跟 map.gd 的 SHOP 一样
LAMPS = {"yakou": (1466.4, 785.6, 1.12), "yajiao": (437.0, 835.0, 1.0)}     # 灯笼正中在哪儿、画多大。跟 map.gd 的 LANTERNS 一样
FLAT = lambda y: ([-900, 2900], [y, y])


class Cut(S):
    """只管黑影，不管纸：put 叠上去的都记着浓淡，最后抠下来"""

    def __init__(s, k, page, far=False):
        super().__init__(k)
        s.far, s.q = far, LY.Q if far else 1.0
        s.o = (LY.AT[page], 644 - LY.Q * 868) if far else (0.0, 0.0)
        s.uq, s.bold = s.u * s.q, 1.85 if far else 1.0
        s.ux, s.uy = (s.xx / s.u - OX - s.o[0]) / s.q, (s.yy / s.u - s.o[1]) / s.q
        s.clear()

    def X(s, x):
        return (s.o[0] + s.q * x + OX) * s.u

    def Y(s, y):
        return (s.o[1] + s.q * y) * s.u

    def clear(s):
        s.c, s.a = np.zeros(s.sh, F), np.zeros(s.sh, F)

    def put(s, a, tone=0.05):
        s.c = s.c * (1 - a) + tone * a
        s.a = s.a * (1 - a) + a

    def off(s, m):
        """刮掉一道"""
        s.c, s.a = s.c * (1 - m), s.a * (1 - m)

    def land(s, x0, x1, prof, h=9.5, seed=4, taper=(10, 10), wob=1.0, step=4.4):
        return ground(s, x0, x1, prof, h * (1.7 if s.far else 1.0), seed, taper, wob, step * (1.6 if s.far else 1.0))

    def model(s, name, x, y, sc, tone=0.05, tilt=0.0):
        """真模型从正侧面涂黑。x、y 是它脚下正中，sc 一米几个单位"""
        L = glb(f"{MODELS}/{name}.glb")
        V = np.vstack([v for v, _ in L])
        c = [(V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1].min()]
        ct, sn = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
        P = [(np.column_stack([(v[:, 0] - c[0]) * ct - (v[:, 1] - c[1]) * sn, (v[:, 0] - c[0]) * sn + (v[:, 1] - c[1]) * ct]), i) for v, i in L]
        mpp = 1 / (sc * s.uq)
        a = shadow(P, s.w, s.h, (s.w / 2 - s.X(x)) * mpp, (s.Y(y) - s.h / 2) * mpp, mpp)
        s.put(np.clip(nd.gaussian_filter(a, (0.5 if s.far else 0.28) * s.k) * (1.75 if s.far else 1.35), 0, 1), tone)

    def line(s, p, w, tone=0.05):
        s.put(s.fill(LineString(p).buffer(w / 2 * s.bold, cap_style=1)), tone)

    def poly(s, p, tone=0.05, am=0.4, seed=0):
        s.put(s.fill(s.rough(Polygon(p), am, 4, seed)), tone)

    def picture(s, f, x, y, one, thick=1.0):
        """贴一张黑白图（白的是影子）。x、y 是它左下角，one 图上一个点是几个单位，thick 细的地方添几成浓，不然缩小了就淡没了"""
        M = np.asarray(Image.open(f).convert("L"))
        im = skia.Image.fromarray(np.ascontiguousarray(np.dstack([M * 0, M * 0, M * 0, M]).astype(np.uint8)))

        def go(c):
            c.translate(float(s.X(x)), float(s.Y(y)))
            c.scale(one * s.uq, one * s.uq)
            c.drawImage(im, 0, -M.shape[0], skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
        s.put(np.clip(s.mask(go) * thick, 0, 1))

    def lamp(s, x, y, q=1.0):
        """灯的黑架子。火和光是游戏里点的"""
        q *= 1.5 if s.far else 1.0
        s.put(s.fill(unary_union([
            box(x - 0.45 * q, y - 11 * q, x + 0.45 * q, y - 6 * q), Polygon([(x - 5.4 * q, y - 4.4 * q), (x + 5.4 * q, y - 4.4 * q), (x + 2.8 * q, y - 7.4 * q), (x - 2.8 * q, y - 7.4 * q)]),
            box(x - 4 * q, y + 4.6 * q, x + 4 * q, y + 6.2 * q), box(x - 4 * q, y - 4.6 * q, x - 3.2 * q, y + 5 * q), box(x + 3.2 * q, y - 4.6 * q, x + 4 * q, y + 5 * q)])))

    def stairs(s, x0, y0, n, dx, dy, tail, seed):
        """木楼梯：一级一级往右上去，底下几根撑子"""
        top = [(x0, y0)]
        for i in range(n):
            top += [(x0 + i * dx, y0 - (i + 1) * dy), (x0 + (i + 1) * dx, y0 - (i + 1) * dy)]
        X, Y = x0 + n * dx + tail, y0 - n * dy
        g = [Polygon(top + [(X, Y), (X, Y + 13), (x0 + n * dx, Y + 13), (x0 + 13 * dx / dy + 6, y0)]).buffer(0)]
        for i in (4, 8, n - 1):
            xx = x0 + (i + 0.6) * dx
            g.append(box(xx - 1.7 * s.bold**0.5, y0 - i * dy + 3, xx + 1.7 * s.bold**0.5, y0 + 1))
        g.append(box(X - 3.6 * s.bold**0.4, Y, X, y0 + 1))
        s.put(s.fill(s.rough(unary_union(g), 0.35, 5, seed)))

    def got(s, pad=3):
        """抠下来，清掉，画下一样。box 是在这张画上的左、上、宽、高"""
        ys, xs = np.where(s.a > 0.004)
        x0, x1, y0, y1 = max(0, xs.min() - pad), min(s.w, xs.max() + pad + 1), max(0, ys.min() - pad), min(s.h, ys.max() + pad + 1)
        a = s.a[y0:y1, x0:x1]
        c = np.where(a > 0.002, s.c[y0:y1, x0:x1] / np.maximum(a, 0.002), 0.05)
        s.clear()
        return dict(img=np.stack([np.clip(c, 0, 1), np.clip(a, 0, 1)], -1), box=[float(x0 / s.u - OX), float(y0 / s.u), float((x1 - x0) / s.u), float((y1 - y0) / s.u)])


def shop(s):
    """屋里那一格：in/shop.png 是从游戏里拍的（shot_shop.gd）"""
    x, y, w, h = SHOP
    im = skia.Image.open(f"{HERE}/in/shop.png").convert(colorType=skia.kRGBA_8888_ColorType)
    sf = skia.Surface(s.w, s.h)
    c = sf.getCanvas()
    c.clear(skia.ColorBLACK)
    c.translate(float(s.X(x)), float(s.Y(y)))
    c.scale(float(w * s.uq / im.width()), float(h * s.uq / im.height()))
    c.drawImage(im, 0, 0, skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
    L = np.array(sf.toarray(colorType=skia.kRGBA_8888_ColorType)).astype(F)[..., :3] / 255 @ np.array([0.2126, 0.7152, 0.0722], F)
    q = s.fill(s.rough(box(x, y, x + w, y + h), 0.35, 6, 9))
    s.c = s.c * (1 - q) + np.clip(L * 1.04, 0.03, 1) * q


def village(k, far=False):
    s = Cut(k, "v", far)
    o = {}
    rg = np.random.default_rng(12)
    w = s.bold
    down = lambda y0, y1: 1 - st(y0, y1, s.uy)
    hang = lambda x, y, wd, h, r: affinity.rotate(box(x - wd / 2, y, x + wd / 2, y + h), r, origin=(x, y))

    # 出城门洞：一面山，左头化进纸里；底下穿过去一条洞，洞里是亮的。井口压着石磨
    s.put(s.fill(s.land(20, 330, ([0, 180, 215, 330], [851, 850.5, 850, 850]), 9.5, 3, (40, 14))) * st(18, 92, s.ux))
    o["V1g"] = s.got()
    cliff = [(-60, 856), (-60, 700), (-22, 694), (6, 703), (30, 684), (46, 690), (66, 664), (88, 672), (104, 655), (121, 664), (134, 686), (149, 691), (153, 714), (168, 728), (166, 752), (181, 766), (186, 792), (203, 806), (207, 830), (222, 853)]
    hole = Polygon([(84, 858), (88, 836), (83, 822), (90, 806), (104, 800), (113, 803), (127, 797), (139, 807), (141, 820), (148, 830), (145, 844), (150, 858)])
    s.put(s.fill(s.rough(Polygon(cliff), 1.7, 5, 6).difference(s.rough(hole, 1.2, 4, 8))) * st(8, 96, s.ux + (s.uy - 770) * -0.10 + s.sm((60, 44), 31) * 2 * 22))
    if not far:
        for a, b in (((92, 722), (136, 708)), ((128, 742), (163, 752)), ((152, 780), (184, 789)), ((96, 762), (132, 756))):
            s.off(s.fill(LineString([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 2.4), b]).buffer(0.5)) * 0.32)
    s.poly([(243, 851), (242.5, 829), (276.5, 829), (276, 851)], 0.055, 0.5, 2)
    s.poly([(237, 829.8), (236.6, 822.4), (281.6, 822), (281.4, 829.6)], 0.05, 0.45, 3)
    s.poly([(240.5, 821), (241, 814), (278, 813.6), (278.2, 820.8)], 0.05, 0.45, 4)
    s.line([(277, 817.2), (291, 815)], 2.5)
    s.line([(289.6, 815.6), (290.4, 806)], 2.2)
    if not far:
        s.off(s.fill(LineString([(239, 821.7), (280, 821.3)]).buffer(0.45)) * 0.5)
    o["V1"] = s.got()

    # 修锁铺：只有屋里才有框
    s.put(s.fill(s.land(334, 570, FLAT(850), 9.5, 4, (12, 12))))
    o["V2g"] = s.got()
    s.put(s.fill(s.rough(Polygon([(343, 852), (342.5, 748), (352, 742), (551, 741.5), (560.5, 748), (560, 852)]), 0.8, 6, 31)))
    shop(s)
    o["V2"] = s.got()

    # 寄居巷：没拆封的箱笼，去晒坪的楼梯
    s.put(s.fill(s.land(572, 792, FLAT(850), 9.5, 5, (8, 10))))
    o["V3g"] = s.got()
    s.stairs(662, 850.5, 14, 7.6, 12.5, 8, 7)
    s.model("zc_trunk_rope", 604, 850.4, 37)
    s.model("zc_trunk_new", 645, 850.4, 33, 0.055)
    s.model("zc_trunk_small", 613, 828.6, 32, 0.05, 4)
    o["V3"] = s.got()

    # 村街：磨刀凳、水桶，挂出来的刀招子，去廊桥的楼梯
    s.put(s.fill(s.land(798, 1170, ([700, 846, 872, 2000], [850, 850, 838, 838]), 9.5, 6, (8, 10))))
    o["V4g"] = s.got()
    s.stairs(1028, 838.5, 13, 8.2, 12.5, 8, 17)
    s.line([(890, 839), (891.6, 752)], 3.2)
    s.line([(890.4, 758), (944, 755.4)], 2.4)
    s.line([(892.4, 777), (908, 757)], 1.6)
    s.line([(908, 757), (908, 767)], 0.9)
    s.line([(934, 756), (934, 766)], 0.9)
    s.poly([(899, 766.8), (938, 765.6), (939.4, 783), (901, 785.6)], 0.05, 0.35, 3)
    s.line([(938.6, 769.2), (953.6, 768)], 3.5)
    if not far:
        s.off(s.fill(Point(934.4, 770.6).buffer(1.5)))
    s.model("zc_tool_grind", 930, 838.4, 38)
    s.model("zc_pail_rope", 977, 838.4, 33, 0.055)
    s.model("zc_seat_stool", 1003, 838.4, 29, 0.055)
    o["V4"] = s.got()

    # 晒坪：竹架上晾着一排布
    s.put(s.fill(s.land(540, 836, FLAT(671), 5.2, 8, (8, 10), 0.6, 4.0)))
    for x in (562, 633, 706, 781, 822):
        s.put(s.fill(box(x - 1.5 * w, 673, x + 1.5 * w, 708)) * down(680, 708), 0.06)
    o["V5g"] = s.got()
    top = lambda x: 607 + 1.8 * np.sin((x - 560) / 38.0)
    for x in (566, 641, 717, 793):
        s.line([(x + rg.uniform(-1, 1), 672), (x, top(x) - 5)], 2.3)
    s.line([(558, top(558))] + [(x, top(x)) for x in range(566, 806, 12)] + [(803, top(803))], 1.9)
    for i, (a, b, h, tone) in enumerate(((574, 603, 47, 0.17), (606, 635, 40, 0.10), (648, 682, 50, 0.14), (686, 711, 33, 0.20), (724, 752, 46, 0.11), (756, 787, 51, 0.17))):
        sway = rg.uniform(-1.5, 2.4)
        up_ = [(a + (b - a) * j / 9, top(a + (b - a) * j / 9) - 0.6) for j in range(10)]
        low = [(a + (b - a) * j / 9 + sway, top(a) + h + 1.5 * np.sin(j * 1.25 + i)) for j in range(9, -1, -1)]
        m = s.fill(Polygon(up_ + low))
        fold = 0.5 + 0.5 * np.sin((s.ux - a) * 2 * np.pi / ((b - a) / 2.6) + i * 1.7 + (s.uy - 610) * 0.02)
        s.put(m, 1.0)
        s.c = np.where(m > 0, s.c * (1 - m) + (tone * (0.72 + 0.5 * fold)) * m, s.c)
    o["V5"] = s.got()

    # 风雨廊桥：柱子往上化进纸里（样子还没挑定，不封顶），梁下一排名签
    s.put(s.fill(s.land(856, 1190, FLAT(671), 5.6, 9, (8, 8), 0.6, 4.0)))
    for x in (884, 972, 1066, 1158):
        s.put(s.fill(Polygon([(x - 7, 674), (x + 7, 674), (x + 9.5, 716), (x - 9.5, 716)])) * down(682, 714), 0.06)
    o["V6g"] = s.got()
    posts = (872, 912, 955, 1000, 1046, 1092, 1136, 1174)
    for x in posts:
        s.put(s.fill(box(x - 1.6 * w**0.6, 556, x + 1.6 * w**0.6, 672)) * st(556, 598, s.uy))
    s.put(s.fill(unary_union([box(866, 601, 1180, 605.4 + w), box(866, 651.5, 1180, 653.3 + 0.8 * w)] + ([] if far else [box(866, 661, 1180, 662.4)]))))
    if not far:
        for x in np.arange(866, 1180, 6.7):
            s.put(s.fill(box(x - 0.45, 652, x + 0.45, 662)), 0.06)
    x = 877.0
    while x < 1172:
        if min(abs(x - p) for p in posts) > 3.4 and rg.random() > 0.16:
            h, d = rg.uniform(8, 13.5), rg.uniform(1.6, 5)
            s.line([(x, 605), (x, 605 + d + 0.5)], 0.55)
            s.put(s.fill(hang(x, 605 + d, 2.7 * w**0.6, h * w**0.25, rg.uniform(-9, 9))), 0.07)
        x += rg.uniform(4.6, 8.4) * w**0.9
    o["V6"] = s.got()

    # 崖边路：寨门口那棵枯树、栏杆、一盏灯，尽头石阶往下
    way = ([1100, 1488, 1492, 1492, 1500, 1500, 1508, 1508, 1516, 1516, 1524, 1524, 1532, 1532, 1540, 1540, 2400], [830, 830, 830, 836.5, 836.5, 843, 843, 849.5, 849.5, 856, 856, 862, 862, 868, 868, 868, 868])
    s.put(s.fill(s.land(1176, 1552, way, 9.5, 10, (9, 3), 0.8, 2.6)))
    o["V7g"] = s.got()
    s.picture(f"{HERE}/in/tree.png", 1276 - 663 * 0.11, 831.4, 0.11, 1.9 if far else 1.5)          # 往左倒，右边一截断枝，树干当中透着天。缩小了这三样还得在
    xs = [1310, 1340, 1371, 1402, 1433, 1462, 1487]
    for x, l in zip(xs, [rg.uniform(-1.6, 1.6) for _ in xs]):
        s.line([(x, 831), (x + l, 808)], 3.0)
    for y in (811.5,) if far else (811.5, 819.5):
        for i in range(len(xs) - 1):
            if y > 815 and i == 2:                                          # 断下来的那根
                s.line([(xs[i], y), (xs[i] + 17, 828)], 2.0)
            else:
                s.line([(xs[i] - 2, y + rg.uniform(-0.8, 0.8)), (xs[i + 1] + 2, y + rg.uniform(-0.8, 0.8))], 2.0)
    lx, ly, q = LAMPS["yakou"]
    s.line([(1447, 831), (1450.6, 800), (1449.6, 771)], 3.6)
    s.line([(1449.4, 775.6), (lx + 0.4, 773.4)], 1.9)
    s.line([(1450.4, 787), (1457, 775.6)], 1.4)
    s.lamp(lx, ly, q)
    o["V7"] = s.got()

    # 往喀斯特荒径去的那截路，淡出去
    if not far:
        s.put(s.fill(s.land(1556, 1712, FLAT(868), 8.5, 21, (2, 60))) * (1 - st(1584, 1706, s.ux))**1.25)
        o["next"] = s.got()
    return o


def karst(k, far=False):
    s = Cut(k, "k", far)
    o = {}
    gy = 868.0

    # 崖脚：两面断墙，一盏灯。左头从崖上一级一级下来，当中往下的口子还没去过
    way = ([-60, 120, 150, 172, 177, 184, 189, 196, 201, 900], [gy - 31, gy - 28, gy - 27, gy - 27, gy - 18, gy - 18, gy - 9, gy - 9, gy, gy])
    if far:
        s.put(s.fill(s.land(160, 200, FLAT(gy), 8.5, 7, (3, 1))))
        s.put(s.fill(s.land(186, 452, FLAT(gy), 9.5, 4, (4, 16)).difference(box(214, gy - 8, 240, gy + 40))))
    else:
        s.put(s.fill(s.land(34, 192, way, 8.5, 7, (60, 1))) * st(40, 176, s.ux)**1.25)
        s.put(s.fill(s.land(186, 452, way, 10.5, 4, (4, 16)).difference(box(214, gy - 8, 240, gy + 40))))
    o["K1g"] = s.got()
    s.picture(f"{HERE}/in/ruin.png", 243, gy + 2, 13.6 / 95.2)
    lx, ly, big = LAMPS["yajiao"]
    q = 1.3 if far else 1.0
    s.put(s.fill(unary_union([box(lx - 10.6 * q, ly - 12.5 * q, lx - 8.4 * q, gy), box(lx - 10.6 * q, ly - 11 * q, lx + 1 * q, ly - 9.2 * q), LineString([(lx - 9.4 * q, ly - 3 * q), (lx - 3 * q, ly - 9.6 * q)]).buffer(0.7 * q)])))
    s.lamp(lx, ly, big)
    o["K1"] = s.got()

    # 残亭：照定了样子的那间残石古亭涂黑。in/pavilion.png 是它的一张画面，1.08 是最亮；53.97 个点一米，(543.7, 575.5) 是图上的 (632, 868)
    s.put(s.fill(s.land(470, 826, FLAT(gy - 1), 9, 9, (22, 2))))
    o["K2g"] = s.got()
    P = np.asarray(Image.open(f"{HERE}/in/pavilion.png")).astype(F) / 255 * 1.08
    q = 15.2 / 53.97 * s.uq
    a = nd.gaussian_filter(P, max(0, 0.42 / q - 0.30))
    ix, iy = (s.xx - (s.X(632.0) - 543.7 * q)) / q, (s.yy - (s.Y(gy) - 575.5 * q)) / q
    L = nd.map_coordinates(a, [iy, ix], order=1, mode="nearest")
    ok = ((ix > 0) & (ix < P.shape[1] - 1) & (iy > 0) & (iy < P.shape[0] - 1)).astype(F)
    b = (1 - st(0.34, 0.66, L)) * ok * st(486, 512, s.ux) * (1 - st(742, 772, s.ux)) * st(706, 740, s.uy) * (1 - st(gy - 1, gy + 9, s.uy))
    s.put(np.clip(b * (1.25 if far else 1.1), 0, 1))
    o["K2"] = s.got()
    return o


def words(k=2.5):
    """名字：蘸着墨写的，边上洇开一点。框从头一个字的左下角算"""
    brush = Brush(FONT)
    o = {}
    for t, z in LY.WORDS.items():
        w, h = int((len(t) * z * 1.12 + 24) * k), int((z * 1.5 + 16) * k)
        a = np.zeros((h, w), np.uint8)
        c = skia.Surface.MakeRasterDirect(skia.ImageInfo.MakeA8(w, h), a, w).getCanvas()
        x, y = 8 * k, (z * 1.12 + 6) * k
        for ch in t:
            p, wide = brush.path(ch, z * k)
            c.save()
            c.translate(float(x), float(y))
            c.drawPath(p, skia.Paint(AntiAlias=True))
            c.restore()
            x += wide + z * k * 0.05
        m = a.astype(F) / 255
        m = np.clip(nd.gaussian_filter(m, 0.5 * k * 0.9) * 1.16 - 0.05 + fib(m.shape, k * 0.9, 2) * 0.03 * (m > 0.02), 0, 1) * (0.90 + 0.10 * smooth(m.shape, 30 * k, 14, 2))
        m = m[:, :int(x + 6 * k)]
        o[t] = dict(img=np.stack([np.full(m.shape, 0.045, F), m], -1), box=[-8.0, -(z * 1.12 + 6), m.shape[1] / k, m.shape[0] / k])
    return o


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    t = time.time()
    pickle.dump({"v": village(2.0), "k": karst(2.0), "wv": village(3.0, True), "wk": karst(3.0, True), "names": words()}, open(f"{WORK}/things.pkl", "wb"))
    print("影子和名字", round(time.time() - t, 1), "秒")
