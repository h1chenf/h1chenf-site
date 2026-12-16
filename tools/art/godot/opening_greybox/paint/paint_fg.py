"""《烛城》开场 · 前景压边（松枝、草丛、路边石）—— 2D 直接画的墨色剪影。

  python paint_fg.py <输出目录>          # 出 art/fg2.png（一整条，视差系数 FAC）

08 §2.1：前景压边 V 0.5–1.5、S ≤ 10%，只放在画面最边上做暗角围合，绝不遮挡战斗路径。所以这里只有两类东西：
  顶上的松枝：只出现在塔被房子挡住的那些路段（不让枝子从塔和塔顶那点火前面扫过去），最低不过 y=78；
  底边的草丛、蕨、石头、歪了的送行石：最高不超过路沿（y≥318），脚底线以上那条活动带完全不碰。
这一层比活动层走得快（FAC 倍），主角一跑起来它从眼前掠过，纵深就出来了。
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import px2d as P  # noqa: E402

H = 360
FAC = 1.3
TRAVEL = 3017.0
W = 640 + int(TRAVEL * FAC) + 8

INK = P.rgb(0.72, 226, 0.09)
INK_LIT = P.rgb(1.30, 224, 0.09)
INK_MID = P.rgb(0.98, 226, 0.09)


def at(screen_x, travel):
    """镜头横移 travel 时出现在屏幕 screen_x 的东西，画在这张图的哪一列。"""
    return int(round(screen_x + travel * FAC))


def put(img, x, y, col):
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
        img[y, x, :3] = col
        img[y, x, 3] = 1.0


def stroke(img, pts, w0, w1, col):
    """一根由粗到细的枝干（折线，逐像素盖圆点）。"""
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i], np.float32), np.array(pts[i + 1], np.float32)
        n = int(np.hypot(*(b - a))) + 1
        for k in range(n + 1):
            t = (i + k / n) / (len(pts) - 1)
            p = a + (b - a) * (k / n)
            r = (w0 + (w1 - w0) * t) / 2.0
            for dy in range(-int(r) - 1, int(r) + 2):
                for dx in range(-int(r) - 1, int(r) + 2):
                    if dx * dx + dy * dy <= r * r + 0.3:
                        put(img, int(round(p[0])) + dx, int(round(p[1])) + dy, col)


def pad(img, rng, cx, cy, rx, ry):
    """一团松针：扁扁的一片，上沿受天光亮一线，上下各戳出几根针。"""
    for y in range(-ry - 2, ry + 3):
        for x in range(-rx - 1, rx + 2):
            e = (x / rx) ** 2 + (y / ry) ** 2
            inside = e <= 1.0
            needle = (not inside) and e <= 1.9 and abs(x) < rx and ((x + int(cx)) % 2 == 0) and rng.random() < 0.55
            if inside or needle:
                up = ((x / rx) ** 2 + ((y - 1) / ry) ** 2) > 1.0 and y < 0
                put(img, cx + x, cy + y, INK_LIT if (inside and up) else (INK_MID if needle and y < 0 else INK))


def bough(img, seed, x, length, direction=1, drop=52):
    """从画面顶上伸进来的一枝松：主枝斜着往下探，分几根小枝，每根托一团松针。"""
    rng = np.random.default_rng(seed)
    d = direction
    pts = [(x, -6), (x + d * length * 0.28, drop * 0.34), (x + d * length * 0.62, drop * 0.52), (x + d * length, drop * 0.74)]
    stroke(img, pts, 6.0, 1.6, INK)
    n = 7
    for i in range(n):
        t = 0.18 + 0.82 * i / (n - 1)
        k = t * (len(pts) - 1)
        j = min(int(k), len(pts) - 2)
        a, b = np.array(pts[j]), np.array(pts[j + 1])
        p = a + (b - a) * (k - j)
        tw = rng.uniform(10, 24)
        down = rng.uniform(4, 18) * (1 if i % 2 else -0.35)
        q = (p[0] + d * tw * rng.uniform(0.2, 1.0), p[1] + down)
        stroke(img, [tuple(p), q], 2.0, 1.0, INK)
        rx = int(rng.uniform(9, 17))
        pad(img, rng, int(q[0]), int(q[1]) - 1, rx, int(rng.uniform(3, 5)))
        if rng.random() < 0.6:
            pad(img, rng, int(q[0] + d * rng.uniform(6, 14)), int(q[1] + rng.uniform(3, 7)), int(rx * 0.7), 3)


def grass(img, seed, x, n=9, hmax=20, base=H):
    """路沿下面的一丛草：从一点散开的细叶，1px 宽，有高有低，朝风的方向弯。"""
    rng = np.random.default_rng(seed)
    for i in range(n):
        h = rng.uniform(0.35, 1.0) * hmax
        lean = rng.uniform(-0.55, 0.25)
        x0 = x + rng.uniform(-n * 0.9, n * 0.9)
        for k in range(int(h)):
            t = k / max(h, 1)
            xx = int(round(x0 + lean * h * t * t))
            put(img, xx, base - 1 - k, INK_LIT if (t > 0.72 and i % 3 == 0) else INK)
            if t < 0.35:
                put(img, xx + 1, base - 1 - k, INK)


def fern(img, seed, x, base=H, h=16):
    """一蓬蕨：几根拱起来的弧，弧上一排小叶。"""
    rng = np.random.default_rng(seed)
    for i in range(5):
        d = rng.choice([-1, 1])
        span = rng.uniform(8, 18)
        top = rng.uniform(0.6, 1.0) * h
        for k in range(int(span)):
            t = k / span
            xx = int(round(x + d * k))
            yy = int(round(base - 1 - top * np.sin(np.pi * min(t * 0.62 + 0.05, 1.0))))
            put(img, xx, yy, INK)
            if k % 2 == 0:
                put(img, xx, yy - 1, INK_MID)
                put(img, xx, yy + 1, INK)


def rock(img, seed, x, w, h, base=H):
    """路边一块石头：压扁的一坨，朝天一侧亮一线，底下长草。"""
    rng = np.random.default_rng(seed)
    top = [h * (1 - abs((i / w) * 2 - 1) ** 2.2) * rng.uniform(0.86, 1.0) for i in range(w)]
    for i in range(w):
        t = int(round(top[i]))
        for k in range(t + 1):
            put(img, x + i, base - 1 - k, INK_LIT if (k == t and i < w * 0.6) else INK)


def stele(img, x, h=30, lean=0.12, base=H):
    """一截歪在路沿下的送行石（石幢）：方柱、收顶，没人扶了（08 §4.4：停滞的生活痕迹）。"""
    for k in range(h):
        xx = int(round(x + lean * k))
        wdt = 7 if k < h - 5 else max(2, 7 - (k - (h - 5)) * 2 + 1)
        off = (7 - wdt) // 2
        for i in range(wdt):
            put(img, xx + off + i, base - 1 - k, INK_LIT if i == 0 and k > 2 else INK)
        if k == h - 6:
            for i in range(-1, 8):
                put(img, xx + i, base - 1 - k, INK_MID)


def build():
    img = np.zeros((H, W, 4), np.float32)
    rng = np.random.default_rng(5)
    # ---- 顶上的松枝：只放在塔被楼挡着的路段
    bough(img, 11, at(660, 420), 150, direction=-1, drop=60)       # 寄居巷中段，从右上角探进来
    bough(img, 23, at(-20, 1500), 170, direction=1, drop=66)       # 村里廊桥前，从左上角
    bough(img, 35, at(650, 1960), 160, direction=-1, drop=58)      # 灯笼铺寨门前，从右上角
    bough(img, 47, at(700, 3017), 185, direction=-1, drop=70)      # 路尽头塌方上面，从右上角（这时塔在画面左半边）
    # ---- 底边：草丛 / 蕨 / 石头，疏密不匀（三五成群，中间留空）
    x = 30.0
    while x < W - 30:
        kind = rng.random()
        if kind < 0.42:
            grass(img, int(x), int(x), n=int(rng.integers(6, 13)), hmax=int(rng.integers(12, 34)))
            if rng.random() < 0.5:
                grass(img, int(x) + 1, int(x + rng.uniform(8, 20)), n=5, hmax=int(rng.integers(8, 18)))
        elif kind < 0.62:
            fern(img, int(x), int(x), h=int(rng.integers(12, 24)))
        elif kind < 0.80:
            w = int(rng.integers(16, 44))
            rock(img, int(x), int(x), w, int(rng.integers(7, 20)))
            grass(img, int(x) + 3, int(x + w * 0.8), n=6, hmax=16)
        x += rng.uniform(24, 70) if rng.random() < 0.6 else rng.uniform(130, 300)
    stele(img, at(70, 2700), h=34, lean=0.14)
    stele(img, at(585, 1180), h=28, lean=-0.10)
    # 村口低街那一小段镜头还没升上去，主角的脚在屏幕 y=340：这一段底边什么都不放
    img[300:, 1100:1660] = 0
    # 不许碰活动带：路沿（屏幕 y≈329）以上 11 行以内可以有草尖，再往上一律清掉（顶上的松枝除外）
    img[82:318] = 0
    return img


def main():
    dst = sys.argv[1]
    os.makedirs(dst, exist_ok=True)
    img = build()
    P.to_png(img[..., :3], img[..., 3]).save(os.path.join(dst, "fg2.png"))
    print("fg2", img.shape[1], "x", img.shape[0], "视差", FAC)


if __name__ == "__main__":
    main()
