"""图三：海上长路。灰海上一条石头长路直通天边，两边立着黑石柱，路沿的碎石里淌着火。主角往画面里头走 64 米。

路、海、石柱全是他图上的像素：
路面　把图上离镜头 10 到 17 米那一段摊平（rect），左右翻、错开头尾，一段段接成 24 米一循环（chain）。
路沿　带尖刺的碎石立在 45 度的斜面上，海的部分抠掉，也接成循环。斜面离远了会糊成一片，所以远处另立一块块从图上抠下来的尖石（石）。
远近　同一块石头离得越远在图上越亮，按图上量的倍数乘（路_远近、岸沿的 gain）；镜头顺着路走，这个倍数在画面上不动。
海　　底色直接用图（抠掉路和石柱，糊开），不动；上头的白丝另存（海_图），站在起点看就是他图上那片海；走近了换成一块块挑边上对得上的拼出来的循环图（quilt，海_纹）。
石柱　从图上抠下来立着，左右两根来回用；远处六根也是。
用法：road.py [路] [沿] [石] [海] [柱]（海、柱要先跑过 sky.py 路）"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ni

import kit as k
import plan as p
import relief as r
from burnt import bigger, join
from fill import fill
from kit import ss
from shore import poly, spread

CAM = p.CAM['路']
F, YH, HC = CAM.f, CAM.yh, CAM.hc
KERB = 4.0          # 路面到这儿为止（米），再往外是路沿
RISE = .90         # 路沿的斜面往外多宽、往上多高
LOOP = 24.          # 路面、路沿几米一循环
FAR = 3000.
# 石柱的轮廓，在放大四倍的小图上描的：左边那根从图上 (150, 16) 起，右边那根从 (1050, 136) 起
LEFT = [(330, 35), (345, 70), (352, 100), (360, 145), (374, 160), (378, 200), (382, 250), (385, 330), (386, 400), (387, 470), (390, 500), (388, 560), (388, 620), (386, 700), (385, 780), (388, 800), (388, 1000), (388, 1200), (390, 1260), (392, 1300), (396, 1370), (392, 1430), (400, 1460), (402, 1540), (405, 1600), (412, 1690), (430, 1690), (440, 1730), (445, 1760), (470, 1770), (490, 1790), (510, 1800), (518, 1806), (500, 1810), (470, 1818), (440, 1826), (400, 1832), (350, 1842), (300, 1840), (250, 1842), (200, 1838), (150, 1838), (100, 1838), (70, 1836), (60, 1834), (110, 1812), (135, 1800), (140, 1770), (150, 1755), (165, 1770), (185, 1750), (200, 1690), (215, 1690), (222, 1660), (230, 1560), (238, 1520), (250, 1510), (250, 1420), (252, 1300), (252, 1100), (256, 1000), (250, 880), (246, 780), (246, 600), (250, 480), (255, 420), (262, 330), (283, 322), (286, 250), (290, 160), (300, 100), (312, 60)]
RIGHT = [(240, 32), (252, 60), (268, 95), (275, 150), (280, 230), (285, 290), (292, 360), (294, 420), (300, 450), (302, 560), (305, 660), (302, 760), (304, 850), (312, 900), (314, 1000), (314, 1090), (325, 1130), (342, 1135), (350, 1180), (370, 1205), (405, 1207), (415, 1230), (440, 1245), (468, 1252), (472, 1256), (440, 1258), (400, 1258), (350, 1262), (300, 1258), (250, 1262), (200, 1254), (150, 1245), (120, 1242), (85, 1241), (120, 1230), (138, 1225), (150, 1195), (162, 1150), (182, 1130), (186, 1060), (192, 1030), (196, 950), (196, 850), (196, 740), (190, 650), (192, 560), (195, 470), (193, 400), (192, 325), (208, 320), (208, 240), (208, 200), (213, 150), (214, 110), (222, 70)]
# 路沿外头那排尖石，一块块描的（图上的像素）；左、右各几块，用的时候可以翻过来
STONES = [
    [(316, 706), (320, 700), (324, 691), (328, 683), (331, 678), (334, 674.5), (335, 677), (337, 682), (340, 686), (342, 688), (346, 684), (347, 680.5), (349, 682), (352, 684), (357, 681), (362, 681), (366, 680), (370, 681), (370, 686), (360, 694), (350, 700), (340, 706), (330, 712), (322, 715), (316, 712)],
    [(280, 731), (284, 722), (287, 715), (291, 714), (296, 711), (303, 709), (310, 709), (316, 710), (318, 711), (312, 718), (304, 724), (296, 731), (288, 737), (281, 737)],
    [(229, 758), (231, 752), (234, 744), (237, 738), (240, 735), (244, 737), (250, 739), (255, 737), (258, 738), (261, 742), (258, 747), (252, 750), (246, 756), (240, 761), (232, 765)],
    [(360, 671), (362, 663), (364, 657), (369, 654), (370, 656), (370, 661), (368, 666), (364, 670), (361, 672)],
    [(373, 662), (376, 654), (379, 645), (380, 639.5), (385, 639), (392, 639), (396, 642), (394, 647), (390, 651), (384, 656), (378, 661), (374, 664)],
    [(400, 640), (402, 633), (404, 627), (406, 626), (408, 630), (410, 626), (412, 622.5), (415, 622), (420, 620), (425, 619), (428, 621), (424, 628), (416, 633), (408, 638), (402, 643)],
    [(434, 612), (436, 603), (439, 602), (441, 596), (444, 594), (447, 596), (450, 596), (452, 599), (448, 604), (442, 609), (437, 614)],
    [(453, 593), (456, 586), (459, 578), (463, 577), (466, 580), (470, 576), (472, 567), (475, 564), (477, 568), (480, 566), (480, 557), (483, 555.5), (486, 558), (488, 554.5), (491, 556), (494, 560), (492, 566), (484, 573), (474, 580), (464, 587), (456, 595)],
    [(497, 551), (498, 539), (501, 536), (504, 529), (507, 528), (509, 532), (512, 525), (514, 518), (516, 519), (519, 522), (522, 515), (524, 519), (528, 512), (529, 503), (532, 500), (535, 501), (537, 505), (540, 503), (540, 510), (532, 518), (524, 526), (516, 533), (508, 540), (502, 548), (499, 554)],
    [(810, 512), (812, 507), (814, 507), (817, 511), (820, 515), (822, 522), (825, 530), (828, 536), (826, 540), (820, 533), (815, 524), (811, 517)],
    [(826, 531), (829, 528), (833, 530), (834, 522), (835, 522), (837, 527), (840, 529.5), (843, 532), (846, 538), (848, 543), (850, 549), (852, 553), (849, 556), (843, 552), (838, 545), (832, 538)],
    [(850, 552), (855, 557), (860, 559), (864, 566), (868, 571), (873, 577), (877, 583), (880, 586), (878, 592), (872, 588), (866, 580), (860, 573), (854, 566), (849, 559)],
    [(879, 586), (884, 586), (887, 583), (890, 585), (893, 590), (897, 589.5), (899, 593), (901, 600), (905, 606), (909, 612), (912, 618), (910, 622), (904, 618), (898, 610), (890, 604), (884, 597)],
    [(937, 640), (944, 640), (948, 636), (952, 636), (956, 641), (960, 646), (963, 644), (967, 648), (972, 656), (977, 663), (981, 668), (985, 677), (988, 686), (990, 694), (986, 698), (978, 690), (970, 680), (962, 671), (954, 662), (946, 652), (940, 646)],
    [(980, 668), (984, 667), (990, 667), (995, 673), (998, 678), (1001, 679), (1005, 684), (1010, 689), (1015, 691), (1020, 692), (1023, 697), (1027, 706), (1031, 714), (1035, 720), (1030, 724), (1020, 720), (1010, 712), (1002, 703), (995, 693), (989, 684), (984, 676)],
    [(1034, 719), (1040, 719), (1046, 722), (1052, 722), (1058, 723), (1061, 727), (1064, 732), (1068, 736), (1075, 735), (1080, 739), (1084, 745), (1090, 750), (1095, 754), (1099, 761), (1101, 767), (1092, 765), (1078, 758), (1066, 748), (1054, 738), (1044, 728)]]
# 石柱，每根：在图上的框、脚在第几行。远处六根又小又黑，照明暗自己抠
POST = dict(左=((158, 20, 288, 480), 473), 右=((1064, 140, 1174, 456), 450), 远一=((534, 296, 564, 376), 373.6), 远二=((580, 334, 602, 374), 371.8), 远三=((620, 342, 640, 373), 371.2), 远四=((700, 341, 720, 373), 371.2), 远五=((728, 308, 757, 375), 372.6), 远六=((838, 277, 874, 377), 374.4))


def ref():
    return np.asarray(Image.open(f'{p.W}/ref_路.png').convert('RGB'), np.float32) / 255


def take(a, x, y):
    return np.stack([ni.map_coordinates(a[..., i], [np.asarray(y) - .5, np.asarray(x) - .5], order=3 if a.shape[-1] == 3 else 1, mode='nearest') for i in range(a.shape[-1])], -1)


def flat(a, h, x0, x1, d0, d1, px, py):
    """把离镜头 d0 到 d1 米、比镜头低 h 米的一块平地摊平：横着是 X，竖着往上是往远处。"""
    X, d = np.meshgrid(x0 + (np.arange(round((x1 - x0) * px)) + .5) / px, d1 - (np.arange(round((d1 - d0) * py)) + .5) / py)
    return take(a, 672 + F * X / d, YH + F * h / d)


def slope(a, side, d0, d1, px, py):
    """路沿那道斜面：从 (4, 0) 往外往上 45 度。竖着往上是往远处，横着是从路边往外。"""
    t, d = np.meshgrid((np.arange(round(RISE * px)) + .5) / px, d1 - (np.arange(round((d1 - d0) * py)) + .5) / py)
    return take(a, 672 + side * F * (KERB + t) / d, YH + F * (HC - t) / d)


def chain(pics, order, lap, edge=1.):
    """一段段首尾接起来，绕成一圈。order：(哪张, 从第几行, 到第几行)；每两段重叠 lap 行，找缝接。第 0 行最远。edge：挑缝时多看重轮廓对不对得上。"""
    seg = [pics[i][a:b] for i, a, b in order]
    T = lambda q: np.swapaxes(q, 0, 1)
    out = []
    for i, q in enumerate(seg):          # 每段的尾巴（近处那头）跟下一段的头接
        n = seg[(i + 1) % len(seg)]
        out.append(q[lap:-lap])
        w = np.r_[1, 1, 1, edge][:q.shape[-1]].astype(np.float32)
        out.append(T(join(T(q[-lap:]) * w, T(n[:lap]) * w)) / w)
    return np.concatenate(out)


def crisp(q, lo, hi):
    """离得远的那头摊平以后竖着发糊：按糊了多少，竖着补一点锐度。"""
    s = np.linspace(hi, lo, len(q))[:, None, None]
    g = lambda n: np.stack([ni.gaussian_filter(q[..., i], (n, .5)) for i in range(q.shape[-1])], -1)
    return np.clip(q + 1.1 * (q - g(1.2)) * ss(.5, 1.5, s) + .9 * (q - g(2.4)) * ss(1.2, 3., s), 0, 1)


def pave():
    """路面：中间的石板、两边刻回字纹的条、再往外的路牙。"""
    a = ref()
    PX, PY, d0, d1 = 96, 52, 10.42, 17.4
    q = flat(a, HC, -KERB, KERB, d0, d1, PX, PY)
    q = crisp(q, PY * d0 ** 2 / F / HC, PY * d1 ** 2 / F / HC)
    H = len(q)
    m = lambda v: int(v * PY)
    o = chain([q, q[:, ::-1]], [(0, 0, H), (1, m(1.2), H), (0, m(2.6), H - m(.6)), (1, 0, H - m(1.5)), (0, m(.6), m(5.0))], m(.75))
    o = o[:round(len(o) / 8) * 8]
    print('路面 一圈', round(len(o) / PY, 2), '米')
    # 离得远的地方比近处亮几倍：按车道横着、按远近竖着量
    n = 96
    lane = (np.arange(256) + .5) / 256 * 2 * KERB - KERB
    far = np.exp(np.linspace(np.log(10.5), np.log(FAR), n))
    fine = np.exp(np.linspace(np.log(10.45), np.log(FAR), 1200))
    X, d = np.meshgrid(lane, fine)
    his = take(a, 672 + F * X / d, YH + F * HC / d)
    w = np.exp(-.5 * ((np.log(fine)[None] - np.log(far)[:, None]) / .16) ** 2)
    his = np.einsum('ij,jkc->ikc', w / w.sum(1, keepdims=True), his)
    mine = np.stack([np.interp(lane, (np.arange(o.shape[1]) + .5) / PX - KERB, ni.gaussian_filter1d(o.mean(0)[:, i], 1.5)) for i in range(3)], -1)
    gain = ni.gaussian_filter(his / np.maximum(mine, .02), (0, 1.5, 0))
    print('远处比近处亮', gain[[0, 24, 48, 72, 95]].mean((1, 2)).round(2))
    r.png('路_远近.png', np.clip(gain / 8, 0, 1) ** .5, True)
    o = np.pad(o, ((8, 8), (0, 0), (0, 0)), 'wrap')
    o = bigger(np.concatenate([o, np.ones_like(o[..., :1])], -1))[16:-16, :, :3]
    r.png('路_面.png', o, True)
    np.savez(f'{p.W}/路.npz', loop=len(o) / 2 / PY)


def curb():
    """路沿：带尖刺的碎石，中间淌着火。左右各一条源，翻过来互相接。"""
    a = ref()
    PX, PY, d0, d1 = 120, 56, 10.42, 17.2
    pics = []
    for side in (-1, 1):
        q = slope(a, side, d0, d1, PX, PY)
        l = ni.gaussian_filter(q @ np.array([.3, .59, .11], np.float32), .8)
        d = d1 - (np.arange(len(q)) + .5) / PY
        sea = np.median(l[:, -10:], 1)
        sea = ni.gaussian_filter1d(ni.maximum_filter1d(sea, 41), 20)[:, None]
        t = (np.arange(q.shape[1]) + .5) / PX
        warm = q[..., 0] - q[..., 2]
        rock = (l < sea * (.66 - .22 * ss(.40, .60, t))[None]) | (warm > .10) | (t[None] < .30)
        rock = ni.binary_opening(rock, np.ones((4, 4)))
        lab, n = ni.label(rock)
        rock = lab == lab[len(q) // 2, 2]
        rock = ni.binary_fill_holes(ni.binary_closing(rock, np.ones((3, 3))))
        al = ss(.34, .66, ni.gaussian_filter(rock.astype(np.float32), (2.4, 1.3)))          # 抹掉一格一格的锯齿
        c = spread(q, ni.binary_erosion(rock, iterations=1).astype(np.float32), 5)
        pics.append(crisp(np.concatenate([c, al[..., None]], -1), PY * d0 ** 2 / F / HC, PY * d1 ** 2 / F / HC))
        print('路沿', side, '石头占', round(float(rock.mean()), 2))
    H = len(pics[0])
    m = lambda v: int(v * PY)
    o = chain(pics, [(0, 0, H), (1, 0, H), (0, m(1.3), H - m(.4)), (1, m(1.6), H), (0, m(.4), m(5.2))], m(1.1), 3.)
    # 每段的亮度：远处的路沿亮几倍
    n = 96
    far = np.exp(np.linspace(np.log(10.), np.log(FAR), n))
    fine = np.exp(np.linspace(np.log(9.5), np.log(FAR), 1200))
    t, d = np.meshgrid(np.linspace(.06, .40, 24), fine)          # 只量石头，别把外头的海量进来
   
    his = np.mean([take(a, 672 + s * F * (KERB + t) / d, YH + F * (HC - t) / d).mean(1) for s in (-1, 1)], 0)
    w = np.exp(-.5 * ((np.log(fine)[None] - np.log(far)[:, None]) / .2) ** 2)
    his = w @ his / w.sum(1, keepdims=True)
    i0, i1 = int(.06 * PX), int(.40 * PX)
    gain = his / o[:, i0:i1, :3].mean((0, 1))
    print('路沿一圈', round(len(o) / PY, 2), '米，远处亮', gain[[0, 24, 48, 72, 95]].mean(1).round(2))
    r.png('沿_远近.png', np.clip(gain / 8, 0, 1)[:, None].repeat(4, 1) ** .5, True)
    o = np.pad(o, ((8, 8), (0, 0), (0, 0)), 'wrap')
    o = bigger(o)[16:-16]
    r.png('路_沿.png', o, True)
    np.savez(f'{p.W}/沿.npz', loop=len(o) / 2 / PY)


def stones():
    """路沿外头一块块尖石抠下来。记下每块靠里那条边的斜度（从天边正中看过去）和最低那行，摆的时候让这条边贴着火槽外沿，放大了也只往外长。"""
    a = ref()
    pics, info = [], []
    for line in STONES:
        q = np.array(line)
        side = 1 if q[0, 0] > 672 else -1
        (x0, y0), (x1, y1) = q.min(0).astype(int) - 3, np.ceil(q.max(0)).astype(int) + 4
        y1 = min(y1, 768)
        m = poly(line, .5, 1)[y0:y1, x0:x1]
        c = spread(a[y0:y1, x0:x1], (m > .7).astype(np.float32), 4)
        g = bigger(np.concatenate([c, m[..., None]], -1).astype(np.float32))
        pics.append(g if side > 0 else g[:, ::-1])          # 一律存成右边的样子
        rows = np.where((m > .5).any(1))[0]
        near = [(np.where(m[y] > .5)[0][0] + x0 - 672 if side > 0 else 672 - x0 - np.where(m[y] > .5)[0][-1]) / (y + y0 - YH) for y in rows]
        info.append((x0 - 672 if side > 0 else 672 - x1, y0 - YH, x1 - x0, y1 - y0, np.quantile(near, .75), q[:, 1].max() - YH))          # 靠里那条边的斜度，摆的时候对到火槽外沿
    W = 512
    o, at, x, y, tall = np.zeros((512, W, 4), np.float32), [None] * len(pics), 0, 0, 0
    for i in sorted(range(len(pics)), key=lambda i: -pics[i].shape[0]):
        h, w = pics[i].shape[:2]
        if x + w > W:
            x, y, tall = 0, y + tall + 6, 0
        o[y:y + h, x:x + w] = pics[i]
        at[i] = (x / W, y / 512, w / W, h / 512)
        x, tall = x + w + 6, max(tall, h)
    r.png('路_石.png', o, True)
    np.savez(f'{p.W}/路_石.npz', info=np.array(info), at=np.array(at))
    print('尖石', len(pics), '块，用到第', y + tall, '行')


def quilt(S, ok, h, w, b, lap, seed=0):
    """拿样子 S（ok 是能用的地方）里的一块块拼一张 h×w、四边接得上的图：每块挑边上对得最好、用得最少的，再找差得最少的缝接上。b、lap：块多高多宽、搭多少。
    平平的块哪儿都好接，不管着就会拼出一片糊：花纹比平常淡的多算一点错。"""
    rng = np.random.default_rng(seed)
    (bh, bw), (lh, lw) = b, lap
    I = np.pad(np.cumsum(np.cumsum(~ok, 0), 1), ((1, 0), (1, 0)))
    fit = (I[bh:, bw:] - I[:-bh, bw:] - I[bh:, :-bw] + I[:-bh, :-bw]) == 0
    at = np.argwhere(fit)
    at = at[(at[:, 0] % 3 == 0) & (at[:, 1] % 6 == 0)]
    fine = (S - ni.gaussian_filter(S, (2, 4))) ** 2
    I = np.pad(np.cumsum(np.cumsum(fine, 0), 1), ((1, 0), (1, 0)))
    rich = np.sqrt((I[bh:, bw:] - I[:-bh, bw:] - I[bh:, :-bw] + I[:-bh, :-bw]) / bh / bw)[at[:, 0], at[:, 1]]
    dull = .10 * np.clip(1 - rich / np.quantile(rich, .7), 0, 1)
    used = np.zeros(len(at))
    o, have = np.zeros((h, w), np.float32), np.zeros((h, w), bool)
    seam = lambda d, *end: ss(-1.5, 1.5, np.arange(d.shape[1])[None] - _seam(d, *end)[:, None])          # 竖缝：缝右边算新的
    for j in range(0, h, bh - lh):
        for i in range(0, w, bw - lw):
            yy, xx = (j + np.arange(bh)) % h, (i + np.arange(bw)) % w
            now, m = o[np.ix_(yy, xx)], have[np.ix_(yy, xx)]
            cost = dull + used * .03 + rng.random(len(at)) * .002
            if m.any():
                v, u = np.where(m[::3, ::6])
                v, u = v * 3, u * 6
                cost += ((S[at[:, :1] + v, at[:, 1:] + u] - now[v, u]) ** 2).mean(1)
            n = cost.argmin()
            used += np.exp(-(((at - at[n]) / (bh * .5, bw * .5)) ** 2).sum(1))          # 用过的地方附近先让一让
            new = S[at[n, 0]:at[n, 0] + bh, at[n, 1]:at[n, 1] + bw]
            d = ni.gaussian_filter((new - now) ** 2, 1.)
            k_ = np.ones((bh, bw), np.float32)
            if m[bh // 2, :lw].all():
                k_[:, :lw] *= seam(d[:, :lw])
            if m[bh // 2, -lw:].all():
                k_[:, -lw:] *= seam(d[:, -lw:][:, ::-1])[:, ::-1]
            if m[:lh, bw // 2].all():
                k_[:lh] *= seam(d[:lh].T, i == 0, True).T          # 横缝的头尾收到块的里侧，免得块角上露一刀直边
            if m[-lh:, bw // 2].all():
                k_[-lh:] *= seam(d[-lh:][::-1].T, i == 0, True).T[::-1]
            k_ = np.where(m, k_, 1)
            o[np.ix_(yy, xx)] = now * (1 - k_) + new * k_
            have[np.ix_(yy, xx)] = True
    print('拼块', len(at), '处可挑，挑得最多的一带', round(float(used.max()), 1), '回')
    return o


def _seam(d, head=False, tail=False):
    """从上到下差得最少的一条竖缝，返回每行在第几列。head、tail：头、尾要不要收到最右边。"""
    H, W = d.shape
    S, back = d[0].copy(), np.zeros((H, W), int)
    if head:
        S[:-1] += 1e6
    for y in range(1, H):
        q = np.stack([np.r_[1e9, S[:-1]], S, np.r_[S[1:], 1e9]])
        back[y] = q.argmin(0) - 1
        S = q.min(0) + d[y]
    j = np.empty(H, int)
    j[-1] = W - 1 if tail else 2 + S[2:-2].argmin()
    for y in range(H - 1, 0, -1):
        j[y - 1] = j[y] + back[y, j[y]]
    return j


def sea():
    a = ref()
    y, x = np.mgrid[0:768, 0:1344].astype(np.float32) + .5
    hide = np.abs(x - 672) < 6.5 / HC * (y - YH) + 7
    for (x0, _, x1, _), foot in POST.values():
        hide |= (x > x0) & (x < x1) & (y < foot + 4)
    hide |= ((x > 178) & (x < 282) & (y < 610)) | ((x > 1078) & (x < 1160) & (y < 580))          # 石柱的倒影
    keep = (~hide & (y > YH - 1.5)).astype(np.float32)
    def smooth(s):
        g = lambda v: ni.gaussian_filter(v, s)
        n = g(keep)
        q = np.stack([g(a[..., i] * keep) for i in range(3)], -1) / np.maximum(n, 1e-6)[..., None]
        j, i = ni.distance_transform_edt(n < .02, return_distances=False, return_indices=True)          # 路底下糊不到的地方，拿最近的颜色垫
        return q[j, i]
    low = [smooth(s) for s in ((1.2, 40), (5, 60), (20, 80))]
    m1, m2 = ss(392, 412, y)[..., None], ss(440, 500, y)[..., None]
    low = (low[0] * (1 - m1) + low[1] * m1) * (1 - m2) + low[2] * m2
    m0 = ss(374, 380, y)[..., None]          # 天边最亮的那两行别糊掉
    low = smooth((.35, 40)) * (1 - m0) + low * m0
    r.png('海_底.png', low[368:].astype(np.float32), True)
    sky = np.asarray(Image.open(f'{p.W}/天_路.png').convert('RGB'), np.float32) / 255          # 海铺不到天边那两行，天的底图上直接垫海
    n = len(sky) // 768
    sky[369 * n:] = np.stack([ni.zoom(low[369:, :, i], n, order=1, grid_mode=True, mode='nearest') for i in range(3)], -1)
    r.png('天_路.png', sky, True)
    # 白丝
    ratio = (a / np.maximum(low, .02)).mean(-1)
    for x0, x1, y1 in ((178, 282, 610), (1078, 1160, 580)):          # 石柱的倒影是竖着一道暗，抹平
        m = ss(x0 - 14, x0 + 6, x) * ss(x1 + 14, x1 - 6, x) * ss(y1 + 40, y1 - 20, y) * (y > 478)
        ratio /= 1 + m * (ni.gaussian_filter(ratio, (22, 3)) / ni.gaussian_filter(ratio, (22, 60)) - 1)
    know = ni.gaussian_filter(1 - ni.binary_dilation((hide | (y < YH + 3)) & ~((x > 178) & (x < 282) & (y > 480) & (y < 610)) & ~((x > 1078) & (x < 1160) & (y > 460) & (y < 580)), iterations=5).astype(np.float32), 2.)
    q = bigger(np.concatenate([(ratio[368:, :, None] / 3).repeat(3, -1), know[368:, :, None]], -1).astype(np.float32))
    r.png('海_图.png', q, True)
    # 循环的那张：丝不管远近，在画面上都差不多粗，所以不摊平，直接拿图上的像素拼，进引擎一档一档按远近放大（ashsea.gdshader）。
    # 图上的丝越往两边越斜（量出来是真平地该有的一半），先扳正，不然进引擎再斜一回就成了一道道刷子印
    xx = 672 + (x - 672) * ((y - YH) / 270).clip(.1) ** .5
    ratio = ni.map_coordinates(ratio, [y - .5, xx - .5], order=3, mode='nearest')
    good = (np.abs(xx - 672) > 7.4 * F / (F * (HC - CAM.sea) / np.maximum(y - YH, 1))) & (np.abs(xx - 672) < 666) & (y > 494) & (y < 764)
    src, ok = [], []
    for g, q in ((good[490:, 672:], ratio[490:, 672:]), (good[490:, 671::-1], ratio[490:, 671::-1])):          # 都存成从路往外
        src += [q, q[::-1, ::-1]]          # 掉个头也用；不能左右翻，翻了挨在一起像一张脸，丝的斜向也不对
        ok += [g, g[::-1, ::-1]]
    S = np.concatenate(src, 1).astype(np.float32)
    okk = np.concatenate([np.pad(g[:, 1:-1], ((0, 0), (1, 1))) for g in ok], 1)
    mean = lambda v: ni.gaussian_filter(v * okk, (22, 60)) / np.maximum(ni.gaussian_filter(okk.astype(np.float32), (22, 60)), 1e-3)
    S = S - mean(S)          # 各处的明暗、丝的浓淡都拉平，块和块才接得上
    S = 1 + S * np.clip(.16 / np.sqrt(np.maximum(mean(S ** 2), 1e-6)), .5, 3.)
    v = quilt(S, okk, 512, 1024, (92, 168), (28, 40), 2)
    print('海 丝的深浅', np.percentile(v, [2, 50, 98]).round(2), '图上', np.percentile(S[okk], [2, 50, 98]).round(2))
    v = np.pad(v / v.mean(), 8, 'wrap')
    v = ni.zoom(v, 2, order=3, grid_mode=True, mode='nearest')
    v = (v + .45 * (v - ni.gaussian_filter(v, 1.5)))[16:-16, 16:-16]
    r.png('海_纹.png', np.clip(v / 3, 0, 1)[..., None].repeat(3, -1), True)


def posts():
    """石柱连着倒影：左右两根放大一倍，远处六根放大三倍。拼在一张图上。"""
    a = ref()
    sky = np.asarray(Image.open(f'{p.W}/天_路.png').convert('RGB').resize((1344, 768), Image.BOX), np.float32) / 255
    lum = np.array([.3, .59, .11], np.float32)
    back = sky @ lum
    back[371:] = ni.gaussian_filter((a @ lum)[371:], (1, 25))
    dark = np.clip(1 - (a @ lum) / np.maximum(back, .02), 0, 1)
    pics, box = [], []
    for n, ((x0, y0, x1, y1), foot) in POST.items():
        if n in '左右':
            m = poly([(150 + x / 4, 16 + y / 4) for x, y in LEFT] if n == '左' else [(1050 + x / 4, 136 + y / 4) for x, y in RIGHT], .45, 2)
            m = m.reshape(768, 2, 1344, 2).mean((1, 3))
        else:
            m = ss(.18, .55, dark) * (np.arange(768) < foot + 1)[:, None]
        cut = (slice(y0, y1), slice(x0, x1))
        c = spread(a[cut], (m[cut] > .75).astype(np.float32), 4)
        q = np.concatenate([c, m[cut][..., None]], -1).astype(np.float32)
        q = bigger(q)
        box.append((x0, y0, x1 - x0, y1 - y0, foot))
        pics.append(q)
    W, H = 640, 1024          # 左、右两根并排，远处六根在第三列从上往下摞
    o = np.zeros((H, W, 4), np.float32)
    at, x, y = [], 0, 0
    for i, q in enumerate(pics):
        h, w = q.shape[:2]
        o[y:y + h, x:x + w] = q
        at.append((x / W, y / H, w / W, h / H))
        x, y = (x + w + 8, 0) if i < 2 else (x, y + h + 8)
    r.png('路_柱.png', o, True)
    np.savez(f'{p.W}/路_柱.npz', name=np.array(list(POST)), box=np.array(box), at=np.array(at))


if __name__ == '__main__':
    os.makedirs(f'{p.W}/出', exist_ok=True)
    for q in sys.argv[1:] or ['路', '沿', '石', '海', '柱']:
        dict(路=pave, 沿=curb, 石=stones, 海=sea, 柱=posts)[q]()
