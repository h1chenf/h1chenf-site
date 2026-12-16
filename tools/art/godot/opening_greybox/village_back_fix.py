"""删掉村落后排长图（art/village_back.png）最右边雾里那栋灰楼（制作人 12-16：吊脚楼后面那栋灰色背景建筑）。

只动这一栋：右端台地上那栋雾里的楼、它里面那棵树和它自己那截雾里的台基墙（y < 263），
下面那道实的条石挡土墙、左边那栋暗色吊脚楼、远处的树都不动。可以重复跑（已经删过就不会再变）。

  python village_back_fix.py <village_back.png> [-o 输出.png] [--看 预览.png]   （交接\工具 里同一份叫 删村后灰楼.py）
"""
import argparse
from collections import deque

import numpy as np
from PIL import Image

Y_WALL = 263      # 这一行往下是实的条石挡土墙（保留）
X_HOUSE = 1216    # 这一列往右全是那栋灰楼（左边那栋暗色吊脚楼的檐角到 1215 为止）
X_MIN = 1178      # 往左最多跟到这里：左边那栋暗色吊脚楼的墙身到 1177 为止，它背后的雾树冠也不动
HAZE = 107        # 雾里的灰楼都比暗色吊脚楼亮：亮度 ≥ 107 的才跟过去


def mask_of(im):
    rgba = np.asarray(im.convert("RGBA")).astype(int)
    lum = rgba[..., 0] * 0.3 + rgba[..., 1] * 0.59 + rgba[..., 2] * 0.11
    alpha = rgba[..., 3]
    h, w = alpha.shape
    m = np.zeros((h, w), bool)
    q = deque()
    for y in range(min(Y_WALL, h)):
        for x in range(X_HOUSE, w):
            if alpha[y, x] > 0:
                m[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= yy < Y_WALL and X_MIN <= xx < w and not m[yy, xx] and alpha[yy, xx] > 0 and lum[yy, xx] >= HAZE:
                m[yy, xx] = True
                q.append((yy, xx))
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("png")
    ap.add_argument("-o", dest="out")
    ap.add_argument("--看", dest="look")
    a = ap.parse_args()
    im = Image.open(a.png).convert("RGBA")
    m = mask_of(im)
    arr = np.asarray(im).copy()
    if a.look:
        v = arr.copy()
        v[m] = (255, 0, 255, 255)
        bg = Image.new("RGBA", im.size, (0, 160, 0, 255))
        bg.alpha_composite(Image.fromarray(v))
        bg.convert("RGB").save(a.look)
    arr[m, 3] = 0
    Image.fromarray(arr).save(a.out or a.png)
    print("[删村后灰楼] 删掉 %d 像素" % int(m.sum()))


if __name__ == "__main__":
    main()
