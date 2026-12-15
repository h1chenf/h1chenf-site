"""从 scene.py 的多层 EXR 导出给 ComfyUI 用的控制图。

  python scene.py alley alley_hd.exr 1280 720      # 先出高清（非像素）渲染
  python export_controls.py alley_hd.exr out_dir/

出三张：
  base.png      3D 渲染底图（图生图 / 编辑模型的 image_1：结构、光、构图都以它为准）
  depth.png     深度图（近白远黑，对数压缩；ControlNet Depth 直接用，不必再跑深度估计）
  lineart.png   结构线稿（深度断层 + 明暗边；ControlNet Canny / Lineart / HED 用）
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixelize import load, to_srgb  # noqa: E402


def main():
    exr, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    rgb, depth, _ = load(exr)
    sky = depth > 1e6
    base = to_srgb(rgb)
    base[sky] = (0.47, 0.50, 0.54)
    Image.fromarray((base * 255).astype(np.uint8)).save(os.path.join(out, "base.png"))
    d = np.clip(depth, 50, 9000)
    v = 1 - (np.log(d) - np.log(50)) / (np.log(9000) - np.log(50))
    v[sky] = 0
    dimg = Image.fromarray((v * 255).astype(np.uint8))
    dimg.save(os.path.join(out, "depth.png"))
    # 线稿：对数深度的梯度（轮廓线）+ 亮度梯度（板缝、瓦垄等内部结构）
    def grad(a):
        gy, gx = np.gradient(a)
        return np.hypot(gx, gy)
    e = np.maximum(grad(np.log(d)) * 40, grad(base.mean(-1)) * 6)
    line = (np.clip(e, 0, 1) > 0.33).astype(np.uint8) * 255
    Image.fromarray(255 - line).filter(ImageFilter.MinFilter(1)).save(os.path.join(out, "lineart.png"))


if __name__ == "__main__":
    main()
