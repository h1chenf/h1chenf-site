"""黑水上那层透明的蜡皮：他图上水面里的亮线（针尖荡开的一圈圈、近处的裂纹）抠出来，倒影去掉（倒影进游戏现算）。
往两边各接长 WIDE 个像素：镜头往旁边挪，近处的水面挪得最多。
用法：water.py          存 WORK/图_水皮.png（水面占图上的第 TOP 行到底）"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cv2, numpy as np
from scipy import ndimage as ni
import plan as p
from fill import fill
from shapes import SHAPES
TOP, WIDE = 757, 280; BOX = (-WIDE, TOP, p.W + WIDE, p.H)          # 这张图盖住用户图上的哪一块
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda x: np.where(x < .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)


def upright(a, n=11):
    """竖着、斜着立起来的线，长过 n 个像素的。"""
    o = np.zeros_like(a); d = n // 2
    for t in (62, 76, 90, 104, 118): k = np.zeros((n, n), np.uint8); e = (int(round(d * np.cos(np.radians(t)))), int(round(d * np.sin(np.radians(t))))); cv2.line(k, (d - e[0], d - e[1]), (d + e[0], d + e[1]), 1, 1); o = np.maximum(o, cv2.morphologyEx(a, cv2.MORPH_OPEN, k))
    return cv2.dilate(o, np.ones((1, 3), np.uint8))


def main():
    t = time.time(); im = cv2.imread(p.REF)[..., ::-1].astype(np.float32) / 255; a = lin(im[TOP:]).astype(np.float32); h, w = a.shape[:2]; V, X = np.mgrid[0:h, 0:w]; V = V + TOP + .5; X = X + .5; c = 1010.0
    streak = np.abs(X - c) < 13 + np.maximum(V - 836, 0) * .44 + 8 * (V > 836); streak &= V > 843          # 白针倒影那一道；针尖底下那团亮留着
    q = a.copy(); hw = (13 + np.maximum(np.arange(h) + TOP - 836, 0) * .44 + 12).astype(int)          # 圈圈左右对称，横着接过去就行
    for i in range(832 - TOP):          # 水面后头那一截针尖抠掉
        g = int(np.interp(i + TOP, [774, 806, 831], [20, 9, 4])); e = np.linspace(0, 1, 2 * g)[:, None]; m = int(c); q[i, m - g:m + g] = a[i, m - g - 5:m - g].mean(0) * (1 - e) + a[i, m + g:m + g + 5].mean(0) * e
    for i in range(844 - TOP, h):
        l, r = int(c) - hw[i], int(c) + hw[i]; e = np.linspace(0, 1, r - l)[:, None]; q[i, l:r] = a[i, l - 14:l].mean(0) * (1 - e) + a[i, r:r + 14].mean(0) * e
    ring = np.empty_like(q)          # 远处：细的横线。每一行竖着看，比上下都亮的才是线
    for k in range(3):
        o9, o15, o23 = (cv2.morphologyEx(q[..., k], cv2.MORPH_OPEN, np.ones((n, 1), np.uint8)) for n in (7, 13, 21)); f = np.clip((V - 790) / 150, 0, 1); base = np.where(f < .5, o9 * (1 - 2 * f) + o15 * 2 * f, o15 * (2 - 2 * f) + o23 * (2 * f - 1)); ring[..., k] = np.maximum(q[..., k] - ni.gaussian_filter(base, (2.0, 7)), 0)
    up = upright(ring); by = np.exp(-np.maximum(np.abs(X - c) - 330, 0) / 60) * ss(905, 875, V); ring = np.maximum(ring - up * (1.25 * (1 - by))[..., None], 0)          # 竖着的是城的倒影：留在水面上，镜头一挪就斜了。圈圈两头拐弯的地方不动
    row = np.median(np.concatenate([q[:, 520:660], q[:, 1380:1500]], 1), 1, keepdims=True); row = ni.gaussian_filter1d(row, 3, axis=0); glow = np.maximum(q - row, 0); mid = np.exp(-((X - c) / 210) ** 2 - ((V - 828) / 34) ** 2)[..., None]; far = ring + (glow - ring) * mid          # 针尖底下那一团亮留着
    shade = np.zeros((h, w)); shade += ss(395, 300, X) * ss(868, 884, V) * ss(1030, 985, V) + ss(1690, 1760, X) * ss(868, 890, V) * ss(1035, 985, V); far *= (1 - .9 * np.clip(shade, 0, 1))[..., None]          # 两只空壳的倒影里也有横线，压掉
    black = ni.gaussian_filter(ni.percentile_filter(q.mean(-1)[::3, ::3], 12, size=(31, 61)), 8); black = cv2.resize(black.astype(np.float32), (w, h)); front = np.maximum(q - (black * 1.15)[..., None] * (q.mean((0, 1)) / q.mean()), 0)
    k = ss(985, 1035, V + 14 * np.sin(X / 90.0))[..., None]; s = far * (1 - k) + front * k; s *= ss(TOP + 14, TOP + 30, V)[..., None]
    for q in ('礁左', '礁右', '岛'): m = np.zeros((p.H, p.W), np.uint8); cv2.fillPoly(m, [np.int32(np.clip(SHAPES[q][0], (-9, 0), (p.W + 9, p.H)))], 1); s *= (1 - ss(.02, .5, ni.gaussian_filter(cv2.dilate(m, np.ones((5, 5), np.uint8))[TOP:].astype(np.float32), 1.5)))[..., None]          # 蜡滩自己是另外的层
    hole = streak & (V > 990); u = srgb(s); sub = np.s_[225:, 760:1270]; f = fill(u[sub].astype(np.float32), hole[sub], ~hole[sub], span=26, r=4, levels=4, seed=5); u[sub] = np.where(hole[sub][..., None], np.clip(f, 0, 1), u[sub]); print('倒影底下补好', round(time.time() - t, 1), flush=True)
    b = cv2.copyMakeBorder(u.astype(np.float32), 0, 0, WIDE, WIDE, cv2.BORDER_REFLECT); X2 = np.arange(b.shape[1]) - WIDE
    for sd in (0, 1):          # 近处两边接长：先照镜子，再重新拼，免得左右对称
        s_ = np.s_[60:, :WIDE + 420] if sd == 0 else np.s_[60:, -(WIDE + 420):]; x = X2[None, s_[1]]; o = (x < 0) if sd == 0 else (x >= w); o = np.repeat(o, h - 60, 0); g = fill(b[s_], o, ~o, span=30, r=4, levels=5, seed=7 + sd); b[s_] = np.where(o[..., None], np.clip(g, 0, 1), b[s_])
    cv2.imwrite(f'{p.WORK}/图_水皮.png', (b[..., ::-1] * 255 + .5).clip(0, 255).astype(np.uint8)); print('水皮', b.shape, round(time.time() - t, 1))


if __name__ == '__main__': main()
