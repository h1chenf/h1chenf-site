"""《烛城》开场 · 画面最上面那层：四角压暗（08 §1.2“暗角压边”）。

  python paint_fx.py <输出目录>

一张 640×360 的透明底黑图：中间完全透明，往四角柔和地压暗。
主角活动的那条横带不压：暗角只在画面最边上围一圈，把眼睛收回中间。
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import px2d as P  # noqa: E402


def vignette(W=640, H=360):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (xx - W / 2) / (W / 2), (yy - H * 0.52) / (H / 2)
    r = np.sqrt((u * 0.92) ** 2 + (v * 0.80) ** 2)
    a = np.clip((r - 0.66) / 0.72, 0, 1) ** 1.8 * 0.50
    a += 0.05 * np.clip((40 - yy) / 40.0, 0, 1) ** 1.5          # 顶上再压一点：天从上往下亮
    a = np.clip(a * 0.85, 0, 0.55)                               # 连续的渐变（12-16：不再抖动分级）
    img = np.broadcast_to(P.rgb(0.35, 228, 0.12), (H, W, 3))
    return np.dstack([img, a])


def main():
    dst = sys.argv[1]
    os.makedirs(dst, exist_ok=True)
    v = vignette()
    P.to_png(v[..., :3], v[..., 3]).save(os.path.join(dst, "fx_vignette.png"))


if __name__ == "__main__":
    main()
