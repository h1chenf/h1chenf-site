"""把 bake_hero_hd.py 烘的主角剪影（360px，全部动作）打成正式游戏油画房间用的图（12-17）。

    python pack_hero_game.py <bake_hero_hd 输出目录> <游戏工程>/oil/art/hero

和 prep_godot.pack_hero 的区别：
  - 每个动作裁到所有帧的并集外框（加 8px 边），不留 1152×768 的空格子：17 个动作解开后约 180 MB，不裁要 900 MB；
  - 刀光（hero_hd_fx.png）也打进来：<动作>_fx.png，只有出刀的动作有；
  - 帧表 hero.json 里 origin 是裁过以后的脚底位置，和像素版 hero_sprites.json 同样的动作名、帧数、事件，
    所以油画房间可以直接照抄像素主角 player.gd 当前的动作和第几帧。
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None
PAD = 8
MAX_W = 4096
FX_BLUR = 12.0      # 刀光三档亮度揉成连续的渐变（360px 主角上的像素）
FX_DEPTH = 14.0     # G 通道：离刀光外缘多少像素算“走到笔触中间”（揉边、收尾变细用）


def fx_depth(a):
    """每个像素离刀光外缘多远（逐步腐蚀数出来，再轻揉一下免得出等高线），按 FX_DEPTH 归一到 0–1。"""
    m = Image.fromarray(((a > 0.5) * 255).astype(np.uint8))
    d = np.zeros(a.shape, np.float32)
    for _ in range(int(FX_DEPTH) + 4):
        d += np.asarray(m) > 0
        m = m.filter(ImageFilter.MinFilter(3))
    d = np.clip(d / FX_DEPTH, 0, 1)
    return np.asarray(Image.fromarray((d * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32) / 255.0


def soften_fx(c):
    """刀光：像素版是 85 / 170 / 255 三档硬边的月牙。油画房间里改成一笔：
    R = 从刀尾到刀身连续变亮（三档揉开），G = 离外缘多深（shader 用它把两边揉虚、刀尾变细）。外形不变。"""
    a = c[..., 3].astype(np.float32) / 255.0
    if not a.any():
        return c
    lv = c[..., 0].astype(np.float32) / 255.0
    blur = lambda x: np.asarray(Image.fromarray((x * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(FX_BLUR))).astype(np.float32) / 255.0
    sm = blur(lv * a) / np.maximum(blur(a), 1e-3)
    out = c.copy()
    out[..., 0] = np.where(a > 0, np.clip(sm * 255 + 0.5, 0, 255), 0).astype(np.uint8)
    out[..., 1] = np.where(a > 0, np.clip(fx_depth(a) * 255 + 0.5, 0, 255), 0).astype(np.uint8)
    out[..., 2] = 0
    return out


def main():
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((src / "hero_hd.json").read_text())
    sheets = {k: np.asarray(Image.open(src / f"hero_hd_{k}.png")) for k in ("shape", "mask", "fx")}
    res = {"px_per_m": meta["px_per_m"], "height_px": meta["height_px"], "edge_px": meta.get("edge_px", 24), "anims": {}}
    total = 0
    for name, a in meta["anims"].items():
        fw, fh, n, y0 = a["frame_w"], a["frame_h"], a["frames"], a["row_y"]
        cells = {k: [s[y0:y0 + fh, i * fw:(i + 1) * fw] for i in range(n)] for k, s in sheets.items()}
        used = np.zeros((fh, fw), bool)
        for k in ("shape", "fx"):
            for c in cells[k]:
                used |= c[..., 3] > 0
        ys, xs = np.nonzero(used)
        x0, y0c = int(max(0, xs.min() - PAD)), int(max(0, ys.min() - PAD))
        x1, y1c = int(min(fw, xs.max() + 1 + PAD)), int(min(fh, ys.max() + 1 + PAD))
        cw, ch = x1 - x0, y1c - y0c
        cols = max(1, min(n, MAX_W // cw))
        rows = (n + cols - 1) // cols
        has_fx = any(c[..., 3].any() for c in cells["fx"])
        for k, suffix in (("shape", ""), ("mask", "_mask"), ("fx", "_fx")):
            if k == "fx" and not has_fx:
                continue
            sheet = np.zeros((rows * ch, cols * cw, 4), np.uint8)
            for i, c in enumerate(cells[k]):
                if k == "fx":
                    c = soften_fx(c)
                r, q = divmod(i, cols)
                sheet[r * ch:(r + 1) * ch, q * cw:(q + 1) * cw] = c[y0c:y1c, x0:x1]
            Image.fromarray(sheet).save(out / f"{name}{suffix}.png")
            total += sheet.nbytes
        res["anims"][name] = {"frame_w": cw, "frame_h": ch, "cols": cols, "frames": n,
                              "origin": [a["origin"][0] - x0, a["origin"][1] - y0c],
                              "fps": a.get("fps", 12), "loop": a.get("loop", True), "events": a.get("events", {}),
                              "fx": bool(has_fx)}
        print("%-12s %2d 帧  格子 %dx%d  %d 列%s" % (name, n, cw, ch, cols, "  带刀光" if has_fx else ""))
    (out / "hero.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print("解开后共 %.0f MB" % (total / 1e6))


if __name__ == "__main__":
    main()
