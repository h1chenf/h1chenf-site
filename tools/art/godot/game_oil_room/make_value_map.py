"""残亭画层的明度小图（12-17，跟着主角的那团光用）。

    python make_value_map.py <游戏工程>/oil/art/painted

把远景、针塔、近景三层按游戏镜头叠成一张（和 layers.json 同一个画布），缩成 1/16，
每格存 CIE L*（0–100 → 0–255 灰度）= 规范 docs/08 §2.1 的明度 V×10。
oil_room.gd 每帧在主角周围一圈查这张图，看他背后有多暗，决定光要加多少。
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

DOWN = 16


def lstar(rgb):
    c = rgb.astype(np.float32) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
    f = np.where(y > 0.008856, np.cbrt(y), 7.787 * y + 16.0 / 116.0)
    return 116.0 * f - 16.0


def main():
    d = Path(sys.argv[1])
    meta = json.loads((d / "layers.json").read_text())
    w, h = meta["canvas"]
    comp = Image.open(d / "far.png").convert("RGBA").resize((w, h))
    tb = meta["tower"]["box"]
    tower = Image.open(d / meta["tower"]["file"]).convert("RGBA").resize((tb[2] - tb[0], tb[3] - tb[1]))
    comp.alpha_composite(tower, (tb[0], tb[1]))
    comp.alpha_composite(Image.open(d / "near.png").convert("RGBA"))
    small = comp.convert("RGB").resize((w // DOWN, h // DOWN), Image.BOX)
    L = lstar(np.asarray(small))
    Image.fromarray(np.clip(L / 100.0 * 255.0 + 0.5, 0, 255).astype(np.uint8)).save(d / "value.png")
    print("value.png", small.size, "V 中位 %.2f  最暗 5%% %.2f" % (np.median(L) / 10, np.percentile(L, 5) / 10))


if __name__ == "__main__":
    main()
