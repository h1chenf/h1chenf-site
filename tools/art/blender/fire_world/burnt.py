"""图四：烧着的裂地。一块块焦石板，裂开的地方底下是火；远处几堆碎石，脚下漏着火苗；天边一排大火。
主角横着走两屏半（X −23.7 到 23.7）。镜头停在正中就是用户的图，左右各能挪 14.4 米。

整片地都是他图上的像素。直接铺平在地上不行：镜头一横着走，石头的断面、碎石就歪成一道道斜线。所以照戏台上布景片的做法：
顺着石板的暗缝把地面从远到近切成一条条（SEAM），每条立着，按自己的远近挪，前一条挡住后一条的脚。
往两边接长的地，是他的图左右翻过来接上的，每条各接各的（wide）。碎石堆单独抠出来当一片（HEAP），后头的地补平。
用法：burnt.py          出 WORK/出/裂_片.png（所有的条和石堆拼在一张上）、WORK/裂_片.npz（每片在哪儿）。天边那排火和地上的金光在 sky.py"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage as ni

import kit as k
import plan as p
import relief as r
from fill import fill
from kit import ss
from shore import poly, spread

CAM = p.CAM['裂']
FH = CAM.f * CAM.hc
PAN = 14.4          # 镜头左右各挪几米；再远，最近那条地就接不满了
# 每条地在图上从第几行开始；684 到 712 那条是人脚下的，正好离镜头 D 米
SEAM = [437, 446, 455, 465, 476, 488, 501, 515, 530, 547, 566, 587, 611, 638, 662, 684, 712, 743, 778]
FOOT = 15
# 碎石堆：轮廓（图上的像素）、脚在第几行。右近那堆被画面切掉一半，拿左半边翻过来接上
HEAP = dict(
    左远=([(-12, 513), (-6, 505), (0, 500), (10, 497), (22, 494), (27, 484), (36, 474), (45, 469), (58, 467), (66, 468), (72, 473), (80, 478), (88, 486), (92, 493), (104, 497), (112, 496), (120, 494), (132, 494), (143, 499), (150, 501), (160, 498), (170, 500), (176, 506), (173, 512), (150, 516), (120, 517), (100, 519), (80, 520), (60, 521), (40, 520), (20, 516), (0, 514)], 517),
    左近=([(100, 584), (116, 577), (128, 573), (140, 566), (148, 560), (158, 555), (168, 551), (180, 548), (192, 542), (204, 538), (216, 535), (226, 536), (236, 540), (244, 539), (256, 537), (270, 540), (285, 542), (300, 542), (312, 541), (322, 542), (333, 540), (343, 539), (355, 539), (364, 542), (372, 546), (384, 546), (400, 546), (412, 548), (425, 547), (440, 546), (455, 547), (468, 550), (479, 555), (483, 560), (470, 563), (455, 564), (440, 565), (422, 568), (412, 573), (395, 575), (375, 577), (350, 579), (330, 579), (300, 579), (290, 582), (275, 587), (262, 590), (245, 591), (225, 591), (200, 592), (175, 592), (155, 591), (140, 592), (125, 590), (110, 588)], 588),
    右远=([(1097, 520), (1104, 516), (1112, 513), (1122, 514), (1132, 509), (1140, 511), (1150, 512), (1160, 513), (1168, 507), (1176, 502), (1186, 497), (1198, 495), (1207, 490), (1220, 489), (1233, 489), (1246, 491), (1262, 492), (1272, 495), (1281, 502), (1290, 507), (1300, 512), (1310, 520), (1318, 530), (1290, 534), (1262, 533), (1240, 534), (1220, 532), (1200, 531), (1180, 531), (1160, 532), (1140, 533), (1120, 530), (1104, 527)], 531),
    右近=([(1095, 562), (1100, 557), (1118, 551), (1130, 553), (1150, 552), (1165, 553), (1180, 548), (1195, 545), (1207, 545), (1213, 540), (1222, 535), (1236, 529), (1246, 522), (1256, 515), (1270, 511), (1282, 508), (1292, 504), (1302, 502), (1314, 505), (1326, 511), (1336, 518), (1350, 525), (1350, 565), (1320, 562), (1290, 563), (1270, 565), (1250, 564), (1240, 568), (1225, 571), (1205, 570), (1190, 568), (1170, 565), (1150, 565), (1130, 566), (1112, 565)], 566))
# 他那一屏以外再摆几堆：哪一堆、X、离镜头几米、左右翻不翻
MORE = [('左近', 33., 27.5, True), ('右近', -27.5, 23.0, True), ('左远', 45., 41., True), ('右远', -43., 35., False), ('左近', -40., 30., False), ('右远', 27.5, 19.5, True)]


def ref():
    return np.asarray(Image.open(f'{p.W}/ref_裂.png').convert('RGB'), np.float32) / 255


def glint(a):
    """天边那堆大火映在地上的一道金光：从图上去掉（它跟着火走，不跟着地走，进引擎再画），石头留灰的。"""
    y, x = np.mgrid[0:768, 0:1344]
    on = np.exp(-(np.abs(x - 662) / 125.) ** 4) * ss(640, 560, y) * (y > 436)
    warm = np.maximum(a[..., 0] - 1.12 * a[..., 2], 0) * on
    b = a.copy()
    b[..., 0] -= warm
    b[..., 1] = np.minimum(b[..., 1], a[..., 1] * (1 - on) + on * b[..., 2] * 1.07)
    return b


def horizon(a):
    """天边那排火的根儿盖到地面上十来行：单独存成一层加在最上头，底下的地拿下面几行补平。"""
    b = a.copy()
    y = np.arange(437, 451)
    calm = ni.gaussian_filter1d(ni.minimum_filter1d(a[449:462], 41, axis=1).mean(0), 30, axis=0)
    calm = np.minimum(calm, np.median(calm, 0))
    m = ss(451, 446, y)[:, None, None]
    b[437:451] = a[437:451] * (1 - m) + m * calm * (1 + .10 * k.noise1w(y * .9, 3))[:, None, None]
    return b


def cuts(a):
    """每道缝在每一列落在第几行：挑一条最暗的路，从左走到右。"""
    l = ni.gaussian_filter(a.min(-1), .7)
    out = []
    for i, y in enumerate(SEAM):
        if i in (0, len(SEAM) - 1):
            out.append(np.full(1344, float(y)))
            continue
        g = .36 * min(y - SEAM[i - 1], SEAM[i + 1] - y)
        if i in (FOOT, FOOT + 1):
            g = min(g, 7.)
        R = np.arange(int(np.ceil(y - g)), int(y + g) + 1)
        c = l[np.minimum(R, 767)] / l[R[0]:R[-1] + 1].mean() + .5 * ((R - y) / g)[:, None] ** 4
        S, back = c[:, 0].copy(), np.zeros((len(R), 1344), int)
        for x in range(1, 1344):
            q = np.stack([np.r_[1e9, S[:-1]] + .10, S, np.r_[S[1:], 1e9] + .10])
            back[:, x] = q.argmin(0) - 1
            S = q.min(0) + c[:, x]
        j = np.empty(1344, int)
        j[-1] = S.argmin()
        for x in range(1343, 0, -1):
            j[x - 1] = j[x] + back[j[x], x]
        out.append(R[j].astype(float))
    return out


def join(A, B):
    """两张一样大的图左右接起来：找一条差得最少的竖缝，缝两边各化开两三个点。"""
    d = ni.gaussian_filter(((A - B) ** 2).sum(-1), (1, 1))
    H, W = d.shape
    S, back = d[0].copy(), np.zeros((H, W), int)
    for y in range(1, H):
        q = np.stack([np.r_[1e9, S[:-1]], S, np.r_[S[1:], 1e9]])
        back[y] = q.argmin(0) - 1
        S = q.min(0) + d[y]
    j = np.empty(H, int)
    j[-1] = 3 + S[3:-3].argmin()
    for y in range(H - 1, 0, -1):
        j[y - 1] = j[y] + back[y, j[y]]
    m = ss(-2.5, 2.5, np.arange(W)[None] - j[:, None])[..., None]
    return A * (1 - m) + B * m


def wide(q, d):
    """把一条地往两边接长：外头再接一张他的图，正好对着镜头挪到头的位置。远的左右翻过来接，近的不翻，这样同一处不会在一屏里看见两回。q [高, 1344, 4]。"""
    e = int(np.ceil(PAN * CAM.f / d)) + 6
    n = min(70, e)          # 重叠多宽
    t = np.arange(-n, e)
    out = []
    for g in (q, q[:, ::-1]):          # 右边；左边翻过来当右边做
        at = e - t - 1 if d > 14.5 else 1344 - e + t          # 外头第 t 列拿图上哪一列
        b = g[:, np.clip(at, 0, 1343)]
        out.append(np.concatenate([join(g[:, 1344 - n:], b[:, :n]), b[:, n:]], 1))
    return np.concatenate([out[1][:, ::-1], q[:, n:1344 - n], out[0]], 1), e


def solid(q, at):
    """人脚下那条不能有窟窿：脚踩的那十几行里又黑又红的几段，换成别处整块的石板，两头找缝接上。at：脚在这条的第几行。"""
    z = ni.gaussian_filter(q[at - 7:at + 7, :, :3], (1, 1, 0))
    bad = ((z.min(-1) < .055) | (z[..., 0] - 1.3 * z[..., 2] > .05)).mean(0) > .22
    bad = ni.binary_dilation(ni.binary_opening(bad, np.ones(4)), np.ones(17))
    find = lambda v: [(x.start, x.stop) for (x,) in ni.find_objects(ni.label(v)[0])]
    runs = sorted(find(~bad), key=lambda v: v[0] - v[1])[:4]
    o, g, n = q.copy(), 16, 0
    for x0, x1 in find(bad):
        at_, end = max(x0 - g, 0), min(x1 + g, 1344)
        while at_ < end:          # 一整块不够长就几块接着铺
            s, e = runs[n % len(runs)]
            n += 1
            w = min(e - s, end - at_)
            b = q[:, s:s + w].copy()
            b[:, :g] = join(o[:, at_:at_ + g], b[:, :g])
            if at_ + w == end:
                b[:, -g:] = join(b[:, -g:], o[:, end - g:end])
            o[:, at_:at_ + w] = b
            at_ += w - (0 if at_ + w == end else g)
    return o


def bigger(q):
    """放大一倍，补一点锐度和细纹。"""
    q = np.stack([ni.zoom(q[..., i], 2, order=3, grid_mode=True, mode='nearest') for i in range(4)], -1)
    q[..., :3] += .45 * (q[..., :3] - np.stack([ni.gaussian_filter(q[..., i], 1.5) for i in range(3)], -1))
    y, x = np.mgrid[0:q.shape[0], 0:q.shape[1]] / 2.
    q[..., :3] *= 1 + .10 * k.fbm(np.stack([x / 5., y / 2.2, 0 * x], -1), 7, 4)[..., None]
    return np.clip(q, 0, 1)


def main():
    a = ref()
    ground = horizon(glint(a))
    # 石堆：抠下来，缺的补全；原来那块地补平
    heaps, hole = {}, np.zeros((768, 1344), bool)
    for n, (line, foot) in HEAP.items():
        pad = 130
        m = poly([(x + pad, y) for x, y in line], .55, 1, 1344 + 2 * pad)
        m = m * ss(foot + 5, foot - 3, np.arange(768) + 2.5 * k.noise1w(np.arange(768) * 0., 1))[:, None]
        hole |= ni.binary_dilation(m[:, pad:-pad] > .04, iterations=2)
        big = np.pad(a, ((0, 0), (pad, pad), (0, 0)))
        seen = np.zeros(m.shape, bool)
        seen[:, pad:-pad] = True
        if n == '右远':          # 右边那块被近的那堆挡着
            seen &= poly([(x + pad, y) for x, y in HEAP['右近'][0]], .55, 1, 1344 + 2 * pad) < .02
        lost = (m > .01) & ~seen
        ys, xs = np.where(m > .01)
        cut = (slice(ys.min() - 2, ys.max() + 3), slice(xs.min() - 2, xs.max() + 3))
        c = big[cut]
        if lost.any():
            c = fill(c, lost[cut], ni.binary_erosion((m > .6) & seen, iterations=1)[cut], span=30, levels=4, first=np.broadcast_to(np.median(big[(m > .6) & seen], 0), c.shape).astype(np.float32))
        c = spread(c, (m[cut] > .5).astype(np.float32), 4)
        q = np.concatenate([c, m[cut][..., None]], -1)
        if n == '右近':
            w = 1344 - (xs.min() - 2 - pad)
            g, t = 40, np.arange(-40, w - 60)
            b = q[:, np.clip(w - 88 - t, 0, w - 1)]          # 以图上第 1300 列为轴翻过来
            q = np.concatenate([q[:, :w - g], join(q[:, w - g:w], b[:, :g]), b[:, g:]], 1)
        heaps[n] = (q, xs.min() - 2 - pad, ys.min() - 2, FH / (foot - CAM.yh))
    ground = fill(ground, hole, span=np.full(768, 9), levels=4)
    line = cuts(ground)
    # 切成一条条，拼进一张大图
    y, x = np.mgrid[0:768, 0:1344].astype(np.float32)
    pics, spec = [], []
    def lay(img, d, u0, v0, name):          # img 已经放大一倍；u0、v0：左上角在图上（镜头停在正中时）哪儿
        for i in range(0, img.shape[1], 4080):
            pics.append(img[:, i:i + 4088])
            spec.append((name, d, u0 + i / 2, v0, pics[-1].shape[1] / 2, img.shape[0] / 2))
    for i in range(len(SEAM) - 1):
        top, low = line[i], line[i + 1]
        d = CAM.D if i == FOOT else FH / ((SEAM[i] + SEAM[i + 1]) / 2 - CAM.yh)
        y0, y1 = int(top.min()) - 2 * (i > 0), int(low.max()) + 4 + (SEAM[i + 1] - SEAM[i]) // 8
        rows = np.arange(y0, y1)
        q = np.empty((len(rows), 1344, 4), np.float32)
        q[..., :3] = ground[np.minimum(rows, 767)]
        dark = .6 * ni.gaussian_filter1d(ground[np.minimum(low, 767).astype(int) - 1, np.arange(1344)], 9, axis=0)          # 露到下一条底下的地方：石板底下的黑
        q[..., :3] += (dark[None] - q[..., :3]) * ss(-1.5, .5, rows[:, None] - low[None])[..., None]
        q[..., 3] = 1 if i == 0 else ss(-.7, .7, rows[:, None] + .5 - top[None])
        q, e = wide(solid(q, 694 - y0) if i == FOOT else q, d)
        lay(bigger(q), d, -e, y0, '条')
    for n, (q, x0, y0, d) in heaps.items():
        lay(bigger(q), d, x0, y0, n)
    # 拼图：高的先放
    W, at, rows = 4096, [None] * len(pics), []
    for i in sorted(range(len(pics)), key=lambda i: -pics[i].shape[0]):
        h, w = pics[i].shape[:2]
        for q in rows:
            if q[1] + w + 4 <= W and h <= q[2]:
                break
        else:
            rows.append(q := [sum(z[2] + 4 for z in rows), 0, h])
        at[i] = (q[0], q[1])
        q[1] += w + 4
    H = 2048 if sum(z[2] + 4 for z in rows) <= 2048 else 4096
    o = np.zeros((H, W, 4), np.float32)
    for (t, l), q in zip(at, pics):
        o[t:t + q.shape[0], l:l + q.shape[1]] = q
    r.png('裂_片.png', o, True)
    np.savez(f'{p.W}/裂_片.npz', name=np.array([s[0] for s in spec]), d=np.array([s[1] for s in spec]), box=np.array([s[2:] for s in spec]), at=np.array([(l / W, t / H, q.shape[1] / W, q.shape[0] / H) for (t, l), q in zip(at, pics)]))
    print('裂地', len(SEAM) - 1, '条', len(pics), '片，拼图用了', sum(z[2] + 4 for z in rows), '行', flush=True)


if __name__ == '__main__':
    os.makedirs(f'{p.W}/出', exist_ok=True)
    main()
