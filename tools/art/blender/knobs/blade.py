"""主角剪影那张图上，把刀单独认出来，存进绿通道：刀口那道线只画在刀上。
刀是图上又细又直、伸到身子外头的那一条：先把细的留下，再挑最长最直的一段。
用法：python blade.py 人.png 出来的.png"""
import sys
import cv2
import numpy as np

COLS, ROWS = 6, 8
im = cv2.imread(sys.argv[1], 0)
h, w = im.shape[0] // ROWS, im.shape[1] // COLS
out = np.zeros_like(im)
rng = np.random.default_rng(3)
for r in range(ROWS):
    for c in range(COLS):
        a = im[r * h:(r + 1) * h, c * w:(c + 1) * w]
        solid = (a > 45).astype(np.uint8)
        thick = cv2.dilate(cv2.morphologyEx(solid, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))), np.ones((3, 3)))
        thin = solid & (1 - thick)
        n, lab, st, _ = cv2.connectedComponentsWithStats(thin)
        best = (0,)
        for i in range(1, n):                                                                # 每一块细的里头，随便挑两点连线，数有多少点落在线上
            y, x = np.nonzero(lab == i)
            if len(x) < 200:
                continue
            for a0, a1 in rng.integers(0, len(x), (300, 2)):
                q = np.array([x[a1] - x[a0], y[a1] - y[a0]], float)
                long = np.hypot(*q)
                if long < 60:
                    continue
                on = np.abs((x - x[a0]) * -q[1] + (y - y[a0]) * q[0]) / long < 5
                if on.sum() > best[0]:
                    best = (int(on.sum()), x[on], y[on])
        if best[0] < 300:
            print("第", r * COLS + c, "格没找到刀")
            continue
        x, y = best[1].astype(float), best[2].astype(float)
        mid = np.array([x.mean(), y.mean()])
        e = np.linalg.eigh(np.cov(np.stack([x, y])))[1][:, 1]
        t = (x - mid[0]) * e[0] + (y - mid[1]) * e[1]
        (x0, y0), (x1, y1) = mid + e * t.min(), mid + e * t.max()
        d = np.array([x1 - x0, y1 - y0]) / np.hypot(x1 - x0, y1 - y0)
        Y, X = np.mgrid[:h, :w]
        off = (X - x0) * -d[1] + (Y - y0) * d[0]                                             # 离刀身中线多远
        run = (X - x0) * d[0] + (Y - y0) * d[1]
        far = np.hypot(x1 - x0, y1 - y0)
        up = off if d[0] < 0 else -off                                                       # 朝上那一侧是刀口
        m = (np.abs(off) < 7) & (run > -12) & (run < far + 12)
        out[r * h:(r + 1) * h, c * w:(c + 1) * w] = np.where(m, np.clip(150 + up * 22, 1, 255), 0)
cv2.imwrite(sys.argv[2], np.dstack([np.zeros_like(im), out, im]))                            # 蓝绿红：红还是原来那张
