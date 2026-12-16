"""油画样片：把画好的背景、Blender 分层遮罩、主角 180px 动作表、濡墨鹤渲染图整理成 Godot 样片工程要的 art/。

用 tools/art/.venv/bin/python 跑（要 numpy + Pillow）：
  python prep_godot.py --scene 画好的整景.png [--far 画好的远景.png] \
      --r1080 /tmp/oil/r1080 --hero /tmp/oil/hero_hd --out ../../godot/oil_sample/art

--scene 不给时用 Blender 结构图（/tmp/oil/struct/scene_1920.png）占位，只为先把工程搭通。
做的事：
  scene.png   整景（画好的），放大到 1920x1080，当底
  fg.png      整景按 Blender 前景（檐顶）遮罩抠出来，叠在角色前面；同一张图抠的，没有接缝
  far.png     远景板（以后横向卷动用；这一屏静止时不显示）
  hero_<动作>.png / hero_<动作>_mask.png   每个动作一张 8 列网格（原表 9216 宽，超过部分显卡上限）
  hero.json   每个动作的格子大小、原点、帧数、帧率
  crane.png / crane_mask.png               濡墨鹤：颜色 + （B=往里离轮廓的距离），和主角共用一个墨 shader
  brush_noise.png                          干笔边用的可平铺竖向笔触噪声
  rain_far.png / rain_near.png             画的雨：竖向干笔细笔触，上下可平铺
  canvas.png                               画布纹（收尾叠一层很淡的）
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

W, H = 1920, 1080
EDGE_PX = 12
ANIMS = ["idle", "walk", "run", "attack1", "attack2", "attack3", "dash", "parry", "hurt"]
COLS = 8
rng = np.random.default_rng(1216)


def load_rgba(p):
    return Image.open(p).convert("RGBA")


def to_1080(im):
    return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)


def shift(im, dx, dy):
    """整体平移，空出来的边用最近一行/列补。"""
    if dx == 0 and dy == 0:
        return im
    arr = np.asarray(im)
    h, w = arr.shape[:2]
    ys = np.clip(np.arange(h) - dy, 0, h - 1)
    xs = np.clip(np.arange(w) - dx, 0, w - 1)
    return Image.fromarray(arr[ys][:, xs])


def inner_distance(alpha_u8, steps=None):
    """往里离轮廓的距离（像素，封顶 steps），用反复 3x3 腐蚀近似。"""
    steps = steps or EDGE_PX
    cur = Image.fromarray(alpha_u8).point(lambda v: 255 if v >= 128 else 0)
    dist = np.zeros(alpha_u8.shape, np.float32)
    for _ in range(steps):
        a = np.asarray(cur) > 0
        dist += a
        cur = cur.filter(ImageFilter.MinFilter(3))
    return dist


def tileable_blur(a, kx, ky):
    """环绕边界的盒式模糊（kx 横、ky 竖），保证贴图能平铺。"""
    out = a.astype(np.float32)
    for axis, k in ((1, kx), (0, ky)):
        if k <= 1:
            continue
        acc = np.zeros_like(out)
        for s in range(-(k // 2), k // 2 + 1):
            acc += np.roll(out, s, axis=axis)
        out = acc / k
    return out


def brush_noise(size=256):
    n = 0
    for kx, ky, w in ((1, 23, 0.5), (3, 9, 0.3), (1, 3, 0.2)):
        b = tileable_blur(rng.random((size, size)), kx, ky)
        b = (b - b.min()) / (b.max() - b.min())
        n = n + w * b
    n = (n - n.min()) / (n.max() - n.min())
    return Image.fromarray((n * 255).astype(np.uint8), "L")


def rain_sheet(w, h, count, len_rng, alpha_rng, width_rng):
    """画的雨：一根根竖向干笔细线，两头收尖、中间有断笔，上下可平铺。白色 + alpha。"""
    a = np.zeros((h, w), np.float32)
    for _ in range(count):
        x = rng.uniform(0, w)
        y0 = rng.uniform(0, h)
        ln = rng.uniform(*len_rng)
        al = rng.uniform(*alpha_rng)
        wd = rng.uniform(*width_rng)
        ys = np.arange(int(ln))
        t = ys / max(ln - 1, 1)
        taper = np.clip(np.minimum(t / 0.25, (1 - t) / 0.35), 0, 1) ** 0.8
        # 干笔断续：沿笔走向的一维噪声
        brk = tileable_blur(rng.random((len(ys), 1)), 1, 5)[:, 0]
        brk = np.clip((brk - brk.mean()) * 4 + 0.75, 0, 1)
        prof = al * taper * brk
        yy = (int(y0) + ys) % h
        x0 = int(np.floor(x))
        fx = x - x0
        # 线宽 1–2.5px：按亚像素位置分到相邻两三列
        for dx, cov in ((0, 1 - fx), (1, fx), (2, max(0.0, wd - 1.5))):
            if cov <= 0:
                continue
            xx = (x0 + dx) % w
            a[yy, xx] = np.maximum(a[yy, xx], prof * min(1.0, cov * wd))
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def canvas_tex(size=512):
    """画布纹：经纬两向细条 + 少量颗粒，均值 128。"""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    weave = np.sin(xx * np.pi / 2.0) * np.sin(yy * np.pi / 2.0)
    jitter = tileable_blur(rng.random((size, size)), 2, 2) - 0.5
    grain = tileable_blur(rng.random((size, size)), 1, 1) - 0.5
    v = 128 + weave * 10 + jitter * 40 + grain * 18
    return Image.fromarray(np.clip(v, 0, 255).astype(np.uint8), "L")


def pack_hero(hero_dir: Path, out: Path):
    meta = json.loads((hero_dir / "hero_hd.json").read_text())
    shape = Image.open(hero_dir / "hero_hd_shape.png")
    mask = Image.open(hero_dir / "hero_hd_mask.png")
    res = {"px_per_m": meta["px_per_m"], "height_px": meta["height_px"], "edge_px": meta.get("edge_px", 12), "anims": {}}
    for name in ANIMS:
        a = meta["anims"].get(name)
        if not a:
            continue
        fw, fh, n = a["frame_w"], a["frame_h"], a["frames"]
        cols = max(1, min(COLS, n, 4608 // fw))
        rows = (n + cols - 1) // cols
        for src, suffix in ((shape, ""), (mask, "_mask")):
            sheet = Image.new("RGBA", (cols * fw, rows * fh), (0, 0, 0, 0))
            for i in range(n):
                cell = src.crop((i * fw, a["row_y"], (i + 1) * fw, a["row_y"] + fh))
                sheet.paste(cell, ((i % cols) * fw, (i // cols) * fh))
            sheet.save(out / f"hero_{name}{suffix}.png")
        res["anims"][name] = {"frame_w": fw, "frame_h": fh, "cols": cols, "frames": n, "origin": a["origin"],
                              "fps": a.get("fps", 12), "loop": a.get("loop", True), "events": a.get("events", {})}
    (out / "hero.json").write_text(json.dumps(res, indent=1))


def prep_crane(r1080: Path, out: Path, layout):
    c = load_rgba(r1080 / "crane.png")
    x0, y0, x1, y1 = c.getbbox()
    pad = 16
    box = (max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad))
    cc = c.crop(box)
    arr = np.asarray(cc)
    dist = inner_distance(arr[..., 3])
    m = np.zeros_like(arr)
    m[..., 2] = np.clip(dist / EDGE_PX * 255, 0, 255).astype(np.uint8)
    m[..., 3] = arr[..., 3]
    cc.save(out / "crane.png")
    Image.fromarray(m, "RGBA").save(out / "crane_mask.png")
    fx, fy = layout["crane_feet"]
    return {"pos": [box[0], box[1]], "size": list(cc.size), "feet": [fx, fy]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="/tmp/oil/struct/scene_1920.png")
    ap.add_argument("--far", default="")
    ap.add_argument("--r1080", default="/tmp/oil/r1080")
    ap.add_argument("--struct", default="/tmp/oil/struct")
    ap.add_argument("--hero", default="/tmp/oil/hero_hd")
    ap.add_argument("--out", required=True)
    ap.add_argument("--shift", default="0,0", help="画好的整景整体平移 dx,dy（1920 像素），对齐 Blender 遮罩；可用 compare.py --align 量")
    ap.add_argument("--fg-grow", type=int, default=2, help="前景遮罩外扩像素（画面和结构图有一点错位时用）")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    r1080, struct = Path(a.r1080), Path(a.struct)
    layout = json.loads((r1080 / "layout.json").read_text())

    scene = shift(to_1080(load_rgba(a.scene)).convert("RGB"), *(int(t) for t in a.shift.split(",")))
    scene.save(out / "scene.png")
    fgm = Image.open(struct / "mask_fg.png").convert("L")
    if a.fg_grow > 0:
        fgm = fgm.filter(ImageFilter.MaxFilter(a.fg_grow * 2 + 1))
    fgm = fgm.filter(ImageFilter.GaussianBlur(0.8))
    fg = scene.copy()
    fg.putalpha(fgm)
    fg.save(out / "fg.png")
    if a.far:
        to_1080(load_rgba(a.far)).convert("RGB").save(out / "far.png")

    pack_hero(Path(a.hero), out)
    crane = prep_crane(r1080, out, layout)
    brush_noise().save(out / "brush_noise.png")
    rain_sheet(1024, 1080, 170, (120, 420), (0.05, 0.16), (1.0, 1.6)).save(out / "rain_far.png")
    rain_sheet(1024, 1080, 60, (220, 640), (0.08, 0.24), (1.3, 2.4)).save(out / "rain_near.png")
    canvas_tex().save(out / "canvas.png")
    (out / "layout.json").write_text(json.dumps({**layout, "crane_sprite": crane,
                                                  "scene_src": str(a.scene)}, indent=1, ensure_ascii=False))
    print("prep ok ->", out)


if __name__ == "__main__":
    main()
