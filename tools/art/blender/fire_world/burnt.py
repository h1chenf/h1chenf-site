"""图四：烧着的裂地。平平的焦石板，裂开的地方底下是暗红的火；远处几堆碎石，脚下漏着火苗；一片片灰摊在低处。
主角横着走三屏（X −26 到 26），脚下 Y=0 那一道不断开，裂口只在他前面和后面。

镜头只会左右挪，所以贴图不从头顶往下铺，而是照镜头看过去的样子一行行铺（relief.view）：石板断面、裂口的壁都有清楚的贴图，
远处也不浪费。地面切成几条，每条是画面上的一段行。
用法：burnt.py [近左 近右 中 远]        出 WORK/出/裂_*.png、WORK/裂_*.npz（网格用的点）。QUICK=2 贴图缩一半。"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur

import kit as k
import plan as p
import relief as r
import skylight as s
from kit import ss

Q = int(os.environ.get('QUICK', 1))
CAM = p.CAM['裂']
SKY = dict(glow=(4.6, 3.6, 2.6), at=90, wide=75, low=(.30, .26, .22), high=(.060, .060, .063), back=(.13, .125, .125))
RED = np.array([1.0, .20, .05])
# 每条：X 从到、画面行从（下）到（上）、贴图宽高、算高度图时 Y 方向几米一格
PART = dict(近左=(-31.5, 0., 792., 594., 4096, 640, .012), 近右=(0., 31.5, 792., 594., 4096, 640, .012), 中=(-52., 52., 598., 506., 4096, 320, .030), 远=(-116., 116., 510., 460., 4096, 224, .10))
# 他图上几处大裂口（X, Y, 半宽 X, 半宽 Y）；两头那两屏是照样子补的
HOLES = [(-4.0, -2.0, 1.9, .8), (-2.2, 2.0, 1.9, 1.1), (-.9, -1.7, .9, .8), (1.7, 1.5, 1.3, .8), (3.3, -2.1, 1.9, .8), (5.9, 2.0, 1.4, .7), (7.6, 1.5, 1.2, .6), (8.8, -1.9, 1.7, .9),
         (-8.6, 2.6, 1.7, .9), (-10.2, -1.9, 2.0, .8), (-14.4, 1.8, 1.9, .9), (-15.6, -2.4, 1.5, .8), (-19.4, 3.0, 2.3, 1.2), (-21.2, -1.8, 1.4, .7), (-25.0, 2.0, 1.6, .8), (13.0, -2.2, 2.0, .9), (12.3, 2.7, 1.8, 1.0), (17.6, 1.7, 1.7, .8), (18.6, -1.9, 1.6, .7), (22.6, 2.6, 2.2, 1.1), (24.2, -2.3, 1.8, .8), (27.5, 2.0, 1.4, .8)]
# 碎石堆（X, Y, 半宽, 半深, 高）；前五处是图上量的
MOUNDS = [(-29., 30.3, 2.5, 1.6, 2.1), (-11.2, 9.5, 1.9, 1.0, 1.05), (-7.4, 9.9, 2.2, .7, .42), (21.3, 22.0, 2.7, 1.5, 1.7), (17.7, 13.5, 2.6, 1.3, 1.55), (-24.5, 31.0, 2.0, .9, .6), (-20.5, 13.2, 2.1, 1.1, 1.1), (-34., 19.0, 3.0, 1.6, 1.8),
          (29.0, 16.0, 2.4, 1.3, 1.3), (38., 27., 3.2, 1.7, 2.0), (2.0, 34.0, 3.0, 1.2, .55), (-26.0, 58.5, 4.5, 1.6, .9), (17.5, 38.0, 3.2, 1.2, .8), (-47., 38., 4.0, 2.0, 2.3), (55., 45., 4.5, 2.0, 2.4), (-10., 45., 3.0, 1.2, .7)]


def ground(X, Y, fine=1.0):
    """返回 高度、颜色深浅、火、灰有多厚。X、Y 是米，任何一块地都从这儿取，接得上。fine：细碎的起伏要几成（远处看不见，省时间）。"""
    n = lambda f, sd, o=4, st=(1., 1.): k.fbm(np.stack([X * f * st[0], Y * f * st[1], 0 * X], -1), sd, o)
    wx, wy = n(.42, 1) * .9 + n(2.2, 3, 3) * .10, n(.42, 2) * .7 + n(2.2, 4, 3) * .10
    path = ss(.45, 1.15, np.abs(Y + .1))                        # 主角脚下这一道不裂开
    calm = .45 + .55 * path
    # 大板子：一块三米来长，各自歪一点；面上一层层薄片剥开，边缘是陡的
    e, i, ox, oy = r.cells((X + wx) / 3.3, (Y + wy) / 2.3, 21, .95, 0)
    e = e * 2.6
    e2, i2, ox2, oy2 = r.cells((X + wx * 1.3) / 1.15, (Y + wy * 1.3) / 1.0, 22, .95, 0)
    e3, i3, *_ = r.cells((X + wx * 1.5) / .42, (Y + wy * 1.5) / .40, 25, .95, 0)
    slab = ((i - .5) * .13 + ox * (i - .45) * .16 + oy * (((i * 7) % 1) - .55) * .22) * calm
    flake = 0
    for f, sd, st, h, cut in ((.40, 5, (.8, 1.2), .060, .95), (1.1, 6, (.8, 1.2), .026, .93), (3.0, 34, (.8, 1.2), .012, .85)):
        t = n(f, sd, 5, st) * 5
        flake = flake + (np.floor(t) + ss(cut, 1.0, t - np.floor(t))) * h
    grit = n(8, 7, 4) * .007 * fine + n(1.6, 8, 4) * .030
    broke = ss(-.05, .35, n(.35, 9))
    chip = ((i2 - .5) * .13 + ox2 * (((i2 * 3) % 1) - .5) * .14 + oy2 * (((i2 * 5) % 1) - .5) * .18) * broke + (i3 - .5) * .022 * broke
    h = slab + (flake + chip) * calm + grit - .20 * (1 - ss(.0, .11 + .08 * n(1.1, 36), e)) - .075 * (1 - ss(.0, .045, e2)) * broke - .02 * (1 - ss(0, .04, e3)) * broke
    # 裂口：顺着板子的缝撑开，边上犬牙交错
    open_ = np.zeros_like(X)
    for cx, cy, a, b in HOLES:
        if abs(Y - cy).min() < 4:
            open_ = np.maximum(open_, np.exp(-((X - cx) / a) ** 2 - ((Y - cy) / b) ** 2))
    open_ = np.maximum(open_, ss(.26, .50, n(.13, 11, 3, (.8, 1.8))) * .70 * ss(4, 8, Y))
    open_ = open_ * path * (1 + .25 * n(1.2, 12))
    edge = e + .12 * n(3.2, 13) + .05 * n(9, 14, 3)
    wide = .92 * open_ ** 1.1
    pit = (1 - ss(wide * .75, wide * .75 + .05, edge)) * ss(.06, .16, open_)
    deep = .10 + .30 * open_
    be, bi, bx, by = r.cells((X + .3 * wx) / .34, (Y + .3 * wy) / .30, 23, .95, 0)
    bed = .22 * (bi - .4) + (bx * (bi - .5) + by * (((bi * 5) % 1) - .5)) * .20 - .09 * (1 - ss(0, .16, be)) + .06 * n(3, 15)
    h = h * (1 - pit) + (-deep + bed) * pit
    # 灰：摊在平的低处，把石头盖平；主角身后多铺一些，黑影子才看得出来
    bias = -.13 + .31 * np.exp(-((Y - 5.0) / 5.5) ** 2) + .10 * np.exp(-((Y - 1.4) / 1.4) ** 2)
    ash = ss(.0, .30, n(.16, 16, 5, (.55, 1.5)) + bias + .10 * n(1.6, 17, 4, (.5, 1.5)) - .9 * (h - .02)) * (1 - pit) * (1 - .8 * ss(.05, .3, open_))
    h = h + ash * (.02 + .010 * n(2.5, 18, 3, (.4, 1.6)) - .42 * (h - .03))
    # 碎石堆底下垫一个土包
    foot = np.zeros_like(X)
    for cx, cy, a, b, tall in MOUNDS:
        if (np.abs(Y - cy) < b * 2).any():
            d = np.sqrt(((X - cx) / a) ** 2 + ((Y - cy) / b) ** 2) + .22 * n(.8, 19)
            h = h + tall * .62 * ss(1.0, .1, d)
            foot = np.maximum(foot, np.exp(-((d - .98) / .13) ** 2) * (Y < cy + .4))
            ash = ash * ss(.75, 1.2, d)
    # 火：裂口底下暗红，几处亮；碎石堆脚下一圈火渣；细缝里偶尔漏一线
    heat = ss(-.05, .50, n(.8, 20) + open_ * .55 - .12)
    hot = ss(-.15, .5, n(1.6, 24, 3))
    fire = pit * heat * (np.exp(-be / (.07 + .14 * hot)) * (.55 + 1.1 * hot) + .75 * hot ** 3 + .08)
    ember = foot * ss(.12, .5, n(1.3, 25)) * ss(-.15, .45, n(6, 26, 3))
    thin = (1 - ss(.0, .022, np.abs(e))) * ss(.12, .45, n(.35, 27)) * ss(-.05, .5, n(4, 28)) * path
    fire = np.maximum.reduce([fire, ember, .6 * thin])
    tone = .034 + .014 * (i - .5) + .016 * n(1.7, 29) + .045 * ss(.0, .7, n(3.6, 30, 5, (.4, 1.6))) * ss(-.3, .5, n(.4, 35))
    tone = np.clip(tone, .010, 1) * (1 - .35 * pit) * (1 - ash) + ash * (.150 + .080 * n(.9, 31, 5, (.4, 1.5)) + .050 * n(4, 33, 4, (.4, 1.6)))
    f4 = lambda a: np.asarray(a, np.float32)
    return f4(h), f4(np.clip(tone, 0, 1)), f4(np.clip(fire, 0, 1.4)), f4(np.clip(ash, 0, 1))


def fit(z, size):
    return np.asarray(Image.fromarray(np.ascontiguousarray(z)).resize(size, Image.BILINEAR))


def bake(name):
    x0, x1, r0, r1, w, l, dy = PART[name]
    w, l, dy = w // Q, l // Q, dy * Q
    c = CAM
    y0, y1 = c.f * (c.hc - .1) / (r0 - c.yh) - c.D - .5, c.f * (c.hc + 1.2) / (r1 - c.yh) - c.D
    x, y = x0 + (np.arange(w) + .5) * (x1 - x0) / w, np.arange(y0, y1, dy)
    X, Y = np.meshgrid(x, y)
    h, a, f, ash = ground(X, Y, 1.0 if name[0] == '近' else .4)
    # 天光算粗一点（方格子），细的明暗另按坡度补：天边亮，朝里的面亮、朝镜头的断面暗
    dx = (x1 - x0) / w
    m = max(dx, dy)
    size = (int(round((x1 - x0) / m)), int(round((y1 - y0) / m)))
    o, ao = r.light(fit(h, size), m, s.dome(**SKY), 4.0, 14, 0)
    o, ao = np.stack([fit(o[..., q], (w, len(y))) for q in range(3)], -1), fit(ao, (w, len(y)))
    sy, sx = np.gradient(h, dy, axis=0), np.gradient(h, dx, axis=1)
    pop = np.clip(1 + 1.1 * np.tanh(-1.6 * sy) - .35 * np.tanh(np.abs(sx) * .8), .10, 3.)
    near = [blur(f, (q / dy, q / dx)) for q in (.07, .30)]
    crease = np.clip(ao / np.maximum(blur(ao, (.5 / dy, .5 / dx)), .05), .25, 1.3) ** 1.6
    lit = o * (a * pop * crease)[..., None] + (near[0] * .9 + near[1] * 1.0)[..., None] * (.007 + a[..., None] * .22) * 2.0 * pop[..., None] ** .5 * RED
    J = r.view(h, c, y0 + c.D, dy, r0, (r1 - r0) / l, l)
    bad = (J < 0).mean()
    J = np.where(J < 0, len(y) - 2, J)
    col, fr, sh = r.pick(lit, J), r.pick(f, J), r.pick(ash, J)
    # 竖着的断面：看到的一段比一格还陡，补上一道道横的石纹
    steep = ss(.8, 3.0, r.pick(sy, J))
    zz = r.pick(h, J)
    grain = k.fbm(np.stack([np.broadcast_to(x, J.shape) * 3.0, zz * 22, 0 * J], -1), 41, 4)
    col = col * (1 + steep * (.9 * grain - .15))[..., None]
    fr = fr * (1 - .88 * steep) * (1 + .5 * grain * steep)
    print(name, '高', round(float(h.min()), 2), round(float(h.max()), 2), '亮', np.round(np.percentile(col.mean(-1), [5, 50, 95]), 4), '灰占', round(float(sh.mean()), 2), '看空', round(float(bad), 4), flush=True)
    r.png(f'裂_色_{name}.png', np.concatenate([col, (sh * .75 + .10)[..., None]], -1)[::-1])
    r.png(f'裂_火_{name}.png', np.clip(fr / 1.4, 0, 1)[::-1, :, None].repeat(3, -1), True)
    np.savez(f'{p.W}/裂_{name}.npz', X=x.astype(np.float32), Y=(y0 + J * dy).astype(np.float32), Z=zz.astype(np.float32), h=h[::2, ::4], x=x[::4], y=y[::2])


PART['试'] = (-9.6, 9.6, 792., 594., 2560, 512, .014)          # 只看当中一屏，调样子用
if __name__ == '__main__':
    for q in sys.argv[1:] or [n for n in PART if n != '试']:
        bake(q)
