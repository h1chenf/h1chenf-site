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


def brush_albedo(size=512, n=1500):
    """一笔笔叠出来的明暗：每笔是一个带毛边的长条（竖向为主），笔内有鬃毛细纹，后画的盖住先画的。
    灰度，均值约 0.5；shader 里拿它乘底色。可平铺。"""
    img = np.full((size, size), 0.5, np.float32)
    for _ in range(n):
        cx, cy = rng.uniform(0, size, 2)
        ln = rng.uniform(46, 150)
        wd = rng.uniform(9, 30)
        ang = rng.normal(0, 0.22)                     # 0 = 竖着
        val = float(np.clip(0.5 + rng.normal(0, 0.17), 0.08, 0.95))
        r = int(np.ceil(max(ln, wd) / 2 + 2))
        ys, xs = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
        u = xs * np.sin(ang) + ys * np.cos(ang)       # 沿笔
        v = xs * np.cos(ang) - ys * np.sin(ang)       # 横过笔
        t = u / (ln / 2)
        half = wd / 2 * (1.0 - 0.35 * np.clip(t, -1, 1) ** 2)
        bristle = np.sin(v * rng.uniform(1.6, 2.6) + rng.uniform(0, 6.28)) * 0.5 + 0.5
        end_rag = 1.0 - np.clip((np.abs(t) - 0.72) / 0.28, 0, 1) * (0.55 + 0.45 * bristle)
        a = (np.abs(v) < half) * (np.abs(t) < 1.0) * np.clip(end_rag, 0, 1)
        a = a * (0.80 + 0.2 * bristle) * rng.uniform(0.7, 1.0)
        stroke = val + (bristle - 0.5) * 0.07 + (t * 0.03)
        yy = (int(cy) + np.arange(-r, r + 1)) % size
        xx = (int(cx) + np.arange(-r, r + 1)) % size
        sub = img[np.ix_(yy, xx)]
        img[np.ix_(yy, xx)] = sub * (1 - a) + stroke * a
    img = (img - img.mean()) / img.std() * 0.16 + 0.5
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "L")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="/tmp/oil/live")
    ap.add_argument("--hero", default="/tmp/oil/hero_x6")
    ap.add_argument("--crane", default="/tmp/oil/r_duel")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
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
