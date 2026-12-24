"""湖面。针上滴下来的蜡在黑水上结了一层透明的薄皮，针尖荡开的涟漪就冻在皮里；近处的皮裂成一大块一大块，裂缝发白。
算三张俯视的图：线（涟漪有多亮）、裂（近处的裂缝）、起伏（倒影怎么抖）。Blender 和 Godot 用同一份。
用法：water.py      存 WORK/水_线.png、水_裂.png、水_起伏.png"""
import numpy as np
import plan as p
from kit import ss, noise1, fbm
X0, Y0, SIZE, N = -34.0, -6.1, 68.0, 4096           # 图盖住哪一块：左下角、边长（米）、几个像素
NEAR = (-18.0, -6.3, 36.0, 17.0)                    # 近处裂缝那张细图：左下角、宽、深


def rings(X, Y):
    dx, dy = X - p.axis(0), Y - p.NY; th = np.arctan2(dx, -dy); r = np.hypot(dx, dy / p.STRETCH) + 1e-6; out = np.zeros_like(X)
    for i, (R, a) in enumerate(p.RINGS):
        w = (1 + .016 * noise1(th * 2.1 + 9, i) + .010 * noise1(th * 6 + 3, i + 20)) * R; near = np.abs(r - w) < .5
        if not near.any(): continue
        t = th[near]; d = (r[near] - w[near]) * (1 + (p.STRETCH - 1) * np.abs(np.cos(t))); wide = (.016 + .0026 * R) * (1 + .5 * noise1(t * 3.3, i + 40)); a_ = a * np.clip(.60 + .62 * noise1(t * 2.7 + 5, i + 60), .12, 1.1) * (.72 + .28 * noise1(t * 17, i + 80)); out[near] = np.maximum(out[near], np.clip(a_, 0, 1) * (np.exp(-(d / wide) ** 2) + (.10 + .22 * np.exp(-R / 2)) * np.exp(-(d / wide / 5) ** 2)))
    return out, r, th


def edge(X, Y):
    """礁石碰着水的地方，一圈发白的细边，外头再淡淡一圈。"""
    import shells
    out = np.zeros_like(X); m = np.zeros(X.shape, bool)
    for cx, cy, a, b, n, top in shells.REEF: m |= ((X - cx) / a) ** 2 + ((Y - cy) / b) ** 2 < 2.2
    z = shells.mound(X[m], Y[m]); P = np.stack([X[m], Y[m], 0 * z], -1); out[m] = np.exp(-((z + .10) / .035) ** 2) * np.clip(.62 + 1.1 * fbm(P / .7, 91, 3), .1, 1) * .55 + np.exp(-((z + .24) / .05) ** 2) * np.clip(.2 + 1.1 * fbm(P / 1.1, 92, 3), 0, 1) * .30; return out


def cracks(X, Y, cell, seed, wide, warp=.55):
    """裂缝网：点阵抖开以后最近的两个点一样远的地方。"""
    P = np.stack([X / cell, Y / cell, 0 * X], -1); U = P[..., 0] + warp * fbm(P * 1.1, seed, 4) + .13 * fbm(P * 5, seed + 9, 3); V = P[..., 1] + warp * fbm(P * 1.1 + 31, seed + 5, 4) + .13 * fbm(P * 5 + 7, seed + 8, 3); i, j = np.floor(U).astype(np.int32), np.floor(V).astype(np.int32); d1 = np.full(X.shape, 9.0, np.float32); d2 = d1.copy()
    h = lambda a, b, s: (np.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453) % 1
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): cx, cy = i + a + .5 + .85 * (h(i + a, j + b, seed) - .5), j + b + .5 + .85 * (h(i + a, j + b, seed + 1) - .5); d = np.hypot(U - cx, V - cy).astype(np.float32); d2 = np.minimum(d2, np.maximum(d1, d)); d1 = np.minimum(d1, d)
    e = (d2 - d1) * cell / 2; f = fbm(P * 2.3, seed + 3, 3); w = wide * np.clip(.7 + 1.5 * f, .25, 2.2); return (np.exp(-(e / w) ** 2) + .10 * np.exp(-(e / w / 6) ** 2)) * np.clip(.72 + 1.2 * f, .05, 1.2)


def near(n=5120):
    """近处的裂缝：最靠前的一排最白（图上就在画面底下那一条），往湖心去越来越淡。"""
    m = round(n * NEAR[3] / NEAR[2]); X, Y = np.meshgrid(NEAR[0] + (np.arange(n) + .5) / n * NEAR[2], NEAR[1] + (np.arange(m) + .5) / m * NEAR[3]); P = np.stack([X, Y, 0 * X], -1); front = .25 * (1 - ss(.4, 3.9, Y + 1.6 * fbm(P / 2.6, 4, 3))) + .75 * (1 - ss(-2.7, .1, Y + 1.2 * fbm(P / 2.6, 4, 3))); mid = (1 - ss(4.4, 10.4, Y + 1.8 * fbm(P / 4, 6, 3))) * .34 * ss(-.10, .35, fbm(P / 4.2, 8, 3)); a = np.maximum(front, mid)
    C = np.maximum(cracks(X, Y, 1.75, 2, .008), np.maximum(.70 * cracks(X, Y, .74, 5, .005) * ss(-.12, .25, fbm(P / 1.2, 12, 3)), .5 * cracks(X, Y, .30, 7, .004) * ss(.0, .3, fbm(P / .8, 16, 3)))); v = 1 - np.abs(fbm(P * [.8, 1.3, 1] / 1.1, 41, 5)) / .035; C = np.maximum(C * np.clip(.62 + 1.5 * fbm(P / 1.9, 44, 3), .15, 1), .9 * np.clip(v, 0, 1) ** 1.5 * ss(-.1, .3, fbm(P / 1.6, 43, 3))); return np.clip(C * a * np.clip(.7 + .9 * fbm(P / .9, 14, 3), .1, 1.1), 0, 1)
def build(n=N):
    g = (np.arange(n) + .5) / n * SIZE; X, Y = np.meshgrid(X0 + g, Y0 + g); R, r, th = rings(X, Y); P = np.stack([X, Y, 0 * X], -1); S = P * [.33, 1, 1]
    line = np.clip(np.maximum(np.maximum(R, edge(X, Y)), .95 * np.exp(-(r / .75) ** 2) + .10 * np.exp(-r / 2.2)), 0, 1); wave = sum(a * np.cos((r - R_) * 2 * np.pi / (.30 + .045 * R_)) * np.exp(-((r - R_) / (.30 + .06 * R_)) ** 2) for R_, a in p.RINGS) * .55; calm = .26 * fbm(S / .26, 21, 3) + .42 * fbm(S / .8, 22, 3) + .5 * fbm(S / 3.0, 23, 2); return line, wave + calm * (.50 + .50 * ss(2, 12, r))


if __name__ == '__main__':
    import sys, time
    from PIL import Image
    t = time.time(); n = 2048 if '快' in sys.argv else N; L, H = build(n); print('线', L.max(), '起伏', H.min(), H.max(), round(time.time() - t, 1), 's'); Image.fromarray((L[::-1] * 255 + .5).astype(np.uint8)).save(f'{p.WORK}/水_线.png'); Image.fromarray((near(2560 if '快' in sys.argv else 5120)[::-1] * 255 + .5).astype(np.uint8)).save(f'{p.WORK}/水_裂.png'); print(round(time.time() - t, 1), 's'); Image.fromarray(np.clip((H[::-1] + 2) / 4 * 65535, 0, 65535).astype(np.uint16)).save(f'{p.WORK}/水_起伏.png')
