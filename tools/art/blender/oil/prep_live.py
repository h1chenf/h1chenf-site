"""油画样片 · 活的 3D 版：准备 Godot 工程 oil_live 的 art/。

这里没有任何“每个场景画一张”的东西，只有：
  scene.glb / scene.json   export_scene.py 导出的 3D 场景（原样拷过来）
  brush_albedo.png         一张所有材质共用的笔触明暗贴图（程序生成的一笔笔色块，可平铺）
  brush_noise.png          干笔边 / 明暗分界 / 屏幕揉边用的竖向笔触噪声
  canvas.png               画布纹
  rain_far.png rain_near.png   画的雨
  hero_*.png hero.json     主角动作表（3D 模型自动烘的，360px，镜头拉远时缩小用）
  crane.png crane_mask.png 濡墨鹤（Blender 渲染的模型图，近镜头分辨率）

用法：python prep_live.py --scene /tmp/oil/live --hero /tmp/oil/hero_x6 --crane /tmp/oil/r_duel --out ../../godot/oil_live/art
"""
import argparse
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

import prep_godot as pg

rng = np.random.default_rng(1217)


def _wrap_blur(a, su, sv):
    """可平铺的高斯模糊（频域里做，su 横向、sv 纵向的像素半径）"""
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-2 * np.pi ** 2 * ((fx * su) ** 2 + (fy * sv) ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g)).astype(np.float32)


def _norm(a, std):
    return (a - a.mean()) / (a.std() + 1e-6) * std


def _mosaic(size, n, warp, stretch=0.7):
    """软边色块：撒 n 个点，每个像素取最近那个点的明度（坐标先被一张平滑噪声带歪，所以块的边是弯的）。可平铺。"""
    pts = rng.uniform(0, size, (n, 2)).astype(np.float32)
    vals = np.clip(0.5 + rng.normal(0, 0.2, n), 0.02, 0.98).astype(np.float32)
    wx = _norm(_wrap_blur(rng.standard_normal((size, size)), warp, warp), 1.0) * warp * 0.55
    wy = _norm(_wrap_blur(rng.standard_normal((size, size)), warp, warp), 1.0) * warp * 0.55
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    xs, ys = xs + wx, ys + wy
    out = np.empty((size, size), np.float32)
    for r0 in range(0, size, 32):
        dx = np.abs(xs[r0:r0 + 32, :, None] - pts[None, None, :, 0])
        dy = np.abs(ys[r0:r0 + 32, :, None] - pts[None, None, :, 1])
        dx = np.minimum(dx, size - dx)
        dy = np.minimum(dy, size - dy) * stretch
        out[r0:r0 + 32] = vals[np.argmin(dx * dx + dy * dy, -1)]
    return out


def _cracks(size, n, warp, width):
    """石面的裂纹：撒 n 个点，相邻两个点的分界线就是一道裂纹（坐标先带歪，线是弯的）；线的粗细、深浅沿途变化。可平铺。"""
    pts = rng.uniform(0, size, (n, 2)).astype(np.float32)
    wx = _norm(_wrap_blur(rng.standard_normal((size, size)), warp, warp), 1.0) * warp * 0.6
    wy = _norm(_wrap_blur(rng.standard_normal((size, size)), warp, warp), 1.0) * warp * 0.6
    ys, xs = np.mgrid[0:size, 0:size].astype(np.float32)
    xs, ys = xs + wx, ys + wy
    out = np.empty((size, size), np.float32)
    for r0 in range(0, size, 32):
        dx = np.abs(xs[r0:r0 + 32, :, None] - pts[None, None, :, 0])
        dy = np.abs(ys[r0:r0 + 32, :, None] - pts[None, None, :, 1])
        dx = np.minimum(dx, size - dx)
        dy = np.minimum(dy, size - dy)
        d = np.sqrt(dx * dx + dy * dy)
        d.partition(1, axis=-1)
        out[r0:r0 + 32] = d[..., 1] - d[..., 0]
    keep = np.clip(_norm(_wrap_blur(rng.standard_normal((size, size)), 22, 22), 1.0) * 0.8 + 0.75, 0.0, 1.0)      # 有的地方裂纹断掉
    return np.clip(1.0 - out / width, 0, 1) * keep


def brush_albedo(size=512):
    """所有材质共用的笔触贴图，三个通道，可平铺：
      R = 色块：大小两层软边色块（像刮刀抹出来的一块块面），石头、苔、山体用它分面；均值 0.5
      G = 干笔丝：竖向拉长的细丝（三种粗细叠在一起），木纹、崖壁水痕用它；均值 0.5
      B = 裂纹和麻点：大小两层裂纹线 + 细麻点，0 = 没有，只有石头用（让石面有碎裂的细节，不是一整块平涂）。
    第一版是硬边的长方条叠的，放大看是一片片尖角碎片；这版块的边是弯的、软的。"""
    g = (_norm(_wrap_blur(rng.standard_normal((size, size)), 1.3, 34), 0.38) + _norm(_wrap_blur(rng.standard_normal((size, size)), 3.0, 80), 0.40)
         + _norm(_wrap_blur(rng.standard_normal((size, size)), 9.0, 170), 0.36))
    g = np.clip(_norm(g, 0.17) + 0.5, 0, 1)
    r = 0.62 * _mosaic(size, 110, 26.0) + 0.38 * _mosaic(size, 520, 10.0)
    r = _wrap_blur(r, 1.6, 1.6) + 0.10 * (g - 0.5)
    r = np.clip(_norm(r, 0.17) + 0.5, 0, 1)
    speck = np.clip(_norm(_wrap_blur(rng.standard_normal((size, size)), 1.2, 1.2), 1.0) - 1.1, 0, 1.5) / 1.5
    c = np.maximum(np.maximum(_cracks(size, 170, 14.0, 2.4), 0.6 * _cracks(size, 900, 6.0, 1.6)), 0.5 * speck)
    c = np.clip(_wrap_blur(c, 0.6, 0.6) * 1.15, 0, 1)
    rgb = np.stack([r, g, c], -1)
    return Image.fromarray((rgb * 255).astype(np.uint8), "RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="/tmp/oil/live")
    ap.add_argument("--hero", default="/tmp/oil/hero_x6")
    ap.add_argument("--crane", default="/tmp/oil/r_duel")
    ap.add_argument("--out", required=True)
    ap.add_argument("--scene-only", action="store_true", help="只换场景和笔触贴图，不重打主角和鹤的图")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.scene_only:
        for f in ("scene.glb", "scene.json"):
            shutil.copy(Path(a.scene) / f, out / f)
        brush_albedo().save(out / "brush_albedo.png")
        print("prep_live (scene only) ok ->", out)
        return
    for f in ("scene.glb", "scene.json"):
        shutil.copy(Path(a.scene) / f, out / f)
    brush_albedo().save(out / "brush_albedo.png")
    pg.brush_noise().save(out / "brush_noise.png")
    pg.canvas_tex().save(out / "canvas.png")
    pg.rain_sheet(1024, 1080, 170, (120, 420), (0.05, 0.16), (1.0, 1.6)).save(out / "rain_far.png")
    pg.rain_sheet(1024, 1080, 60, (220, 640), (0.08, 0.24), (1.3, 2.4)).save(out / "rain_near.png")
    pg.pack_hero(Path(a.hero), out)
    layout = json.loads((Path(a.crane) / "layout.json").read_text())
    pg.EDGE_PX = 24
    crane = pg.prep_crane(Path(a.crane), out, layout)
    crane["px_per_m"] = layout["px_per_m"]
    (out / "crane.json").write_text(json.dumps(crane, indent=1))
    print("prep_live ok ->", out)


if __name__ == "__main__":
    main()
